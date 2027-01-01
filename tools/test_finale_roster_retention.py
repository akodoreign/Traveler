"""Joined-party return tests. Run --engine all in order for separate playbot controls."""
from pathlib import Path
from itertools import permutations
import json
import re
import sys
import unittest
import uuid
import hoshi_return


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
OUT = ROOT / "_art/preview/bot"
TRACE = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FIRST = ("hoshi", "alternate")
CASES = ("masks", *FIRST, "again", "saved", "resume", "onsite", "reload")
MARKERS = ((151, 89, 286), (509, 106, 434), (529, 103, 830), (273, 94, 573),
           (297, 95, 698), (379, 97, 953), (413, 83, 1031), (438, 102, 1154))
CODAS = ((140, 11, 101), (200, 17, 102), (528, 12, 103), (242, 25, 104),
         (281, 6, 106), (413, 10, 107), (455, 9, 105), (382, 15, 105), (456, 28, 100))


def walk(commands):
    for command in commands:
        yield command
        for arm in command.get("cmdblocks", []):
            yield from walk(arm)


class Reunion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT / "data/map.json").read_bytes())

    def event(self, mid, number):
        return self.maps[f"M{mid}"]["event"][f"#{number}#"]

    def test_eight_road_markers(self):
        keys = set()
        for i, (mid, n, chapter) in enumerate(MARKERS):
            event = self.event(mid, n)
            self.assertEqual(event["reqs0"], [{"lvar": f"G{chapter}", "op": "==", "rvar": True}])
            first = event["page"][0]["cmdblock"]
            self.assertEqual((first[2]["lvar"], first[2]["rvar"]), (f"G{1234+i}", True))
            save, direct, decline = first[4]["cmdblocks"]
            keys.add(save[0]["code"])
            self.assertEqual(save[1]["cmd"], "cmd_showui")
            self.assertEqual(save[2]["code"], '::rpgvar["G1398"] = 0;')
            self.assertEqual(save[3:], direct)
            self.assertFalse(any("pathFinale" in c.get("code", "") for c in walk(decline)))
            choice = direct[1]["cmdblocks"][0][1]
            guard, decision = choice["cmdblocks"][8]
            self.assertIn("pathsWalked() >= 8", guard["code"])
            enter, locked = decision["cmdblocks"]
            self.assertEqual(enter[0]["code"], "::Rokugan.pathFinale(); Y = false;")
            self.assertEqual((enter[1]["lvar"], enter[1]["rvar"]), ("G1800", True))
            self.assertEqual(enter[-1]["dest"]["mapid"], "M120")
            self.assertFalse(any(c["cmd"] == "cmd_mapmove" for c in walk(locked)))
        self.assertEqual(len(keys), 8)

    def test_first_and_legacy_reunions(self):
        inn = self.event(120, 500)["page"][1]
        self.assertEqual({g["lvar"]: g["rvar"] for g in inn["reqs"]}, {"G1801": False, "G1800": True})
        scene = inn["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual((scene[0]["lvar"], scene[0]["rvar"]), ("G1801", True))
        self.assertEqual(scene[1]["code"], "::Rokugan.fJoinAll();")
        plain = self.event(444, 3)["page"][1]["cmdblock"][0]["cmdblocks"][0][1]
        self.assertEqual(plain["reqs"], [{"lvar":"G1801","op":"==","rvar":True}])
        self.assertEqual([sum("fJoinAll()" in c.get("code", "") for c in walk(a))
                          for a in plain["cmdblocks"]], [0, 1])

    def test_cutaways_keep_their_own_lead(self):
        for mid, n, player in [(453, 5, 100), (453, 501, 100), *CODAS]:
            scene = self.event(mid, n)["page"][1]["cmdblock"][0]["cmdblocks"][0]
            scripts = [c["code"] for c in walk(scene) if "fLead(" in c.get("code", "")]
            self.assertEqual(len(scripts), 1)
            self.assertIn(f'fLead( "P{player}")', scripts[0])
            self.assertEqual("fJoinAll()" in scripts[0], mid == 456)
            self.assertFalse(any("gid" in c for c in walk(scene)))
            if mid == 453:
                self.assertEqual((scene[0]["lvar"], scene[0]["rvar"]), ("G1208", True))
            if mid == 456:
                self.assertEqual((scene[0]["lvar"], scene[0]["rvar"]), ("G1206", True))
                self.assertEqual((scene[17]["lvar"], scene[17]["rvar"]), ("G1207", True))

    def test_no_one_leaves_before_the_last_journey(self):
        # The shrine finishes in the glade itself. The other four have to send
        # the crew back there, including on the sword and Orochi retries.
        routes = {
            "G1197": [(453, 5, 1)],
            "G1218": [(463, 3, 1), (463, 4, 0)],
            "G1221": [(464, 2, 1), (464, 3, 0)],
            "G1803": [(421, 500, 0)],
            "G1804": [(615, 500, 0)],
        }
        expected = {flag: True for flag in routes}
        expected.update(G1800=True, G1208=False)
        gates = {}
        for flag, sites in routes.items():
            for mid, number, index in sites:
                page = self.event(mid, number)["page"][index]
                commands = list(walk(page["cmdblock"]))
                gate, = [c for c in commands if c["cmd"] == "cmd_if"
                         and any(g["lvar"] == "G1197" for g in c["reqs"])]
                self.assertTrue(all(g["op"] == "==" for g in gate["reqs"]))
                checks = {g["lvar"]: g["rvar"] for g in gate["reqs"]}
                self.assertEqual(checks, expected)
                target = "M140" if mid == 453 else "M453"
                self.assertEqual([c["dest"]["mapid"] for c in walk(gate["cmdblocks"][0])
                                  if c["cmd"] == "cmd_mapmove"], [target])
                if mid != 453:
                    self.assertFalse(any("fLead(" in c.get("code","") for c in commands))
                    self.assertTrue(any(c.get("lvar") == flag and c.get("rvar") is True
                                        for c in commands[:commands.index(gate)]))
                else:
                    self.assertEqual(page["reqs"], gate["reqs"])
                gates.setdefault(flag, []).append(checks)
        for order in permutations(routes):
            active = {"G1800"}
            for index, flag in enumerate(order):
                active.add(flag)
                for gate in gates[flag]:
                    self.assertEqual(all((g in active) == state for g, state in gate.items()), index == 4)


def engine(case):
    import playbot
    assert case in CASES
    name = "retain_" + case
    args = [name, "encinc 0", "clock 11"]
    steps = ["wait 6380", TRACE, "wait 850"]
    flags = ["G286", "G1230"] + [f"G{n}" for n in range(1235,1242)]
    choice = ""
    slot = None
    packet = Path("tmp") / ("retain_" + uuid.uuid4().hex + ".bin")
    if case not in FIRST:
        flags.append("G1234")
    if case in ("masks", "again", "onsite"):
        flags += ["G1800", "G1801", "G1363"]
    if case in ("saved", "onsite"):
        args.append("retaindata " + packet.as_posix())
    if case in (*FIRST, "again", "saved", "onsite"):
        steps += ["warp M151 84.5 42.9", "wait 6390", "face 84 44", "wait 1460", TRACE]
    if case in (*FIRST, "again"):
        choice = "1" if case == "again" else "1,8"
        steps += ["hold z 216", "until G1177 6400", "wait 1140"]
    if case == "onsite":
        # Decline travel. No selector or transfer should interrupt the second Check.
        choice = "2,0"
        steps += ["hold z 216", "until G1177 6400", "wait 2440", TRACE,
                  "face 84 44", "wait 620", "hold z 216", "wait 3520", TRACE]
    if case in ("resume", "reload"):
        if case == "resume":
            choice = "0"
        source = "retain_saved" if case == "resume" else "retain_onsite"
        data = (OUT / source / "state.bin").read_bytes()
        assert len(data) > 1024
        flags = ["G000"]
        steps = ["wait 4200"]
        if case == "reload":
            steps += ["untilmap M151 32000", "wait 3160", TRACE]
        folder = Path(playbot.TOOL) / "savedata"
        folder.mkdir(exist_ok=True)
        slot = next(folder/f"save{n:03d}.bin" for n in range(90, 97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave " + slot.stem[4:])
        with slot.open("xb") as f:
            f.write(data)
    if case in (*FIRST, "again", "resume"):
        steps += ["untilmap M120 47000", "wait 2950", TRACE]
    try:
        _, late = playbot._launch(name, "M903", 27.5, 22.5, steps+["wait 1010"],
            lead={"resume": "", "reload": "", "hoshi": "P100"}.get(case, "P104"), vars_=",".join(flags),
            lv="1", choice=choice, extra=args, fast=True, quiet=True, hidden=True, laptop=True, secs=109)
        assert not late
        if case in ("saved", "onsite"):
            path = Path(playbot.TOOL) / packet
            b = path.read_bytes()
            assert len(b) > 1024
            (OUT / name / "state.bin").write_bytes(b)
            path.unlink()
    finally:
        if slot:
            assert slot.read_bytes() == data
            slot.unlink()
    verify(case)


def verify(case):
    log = (OUT / ("retain_" + case) / "log.txt").read_text(errors="replace")
    assert "[RT] BOT finished" in log and not re.search(
        r"compile error|BOT evalf .* threw|AN ERROR|Exception in thread|NOT (?:set|reached)|EventRunner ERROR", log)
    rows = re.findall(r"^\[RETAIN\] (.+)$", log, re.M)
    assert rows
    if case == "masks":
        assert log.count("[RETAIN-EXCLUDE]") == 25 and "guards complete" in rows
    elif case == "saved":
        assert "saved M151" in rows
    else:
        assert log.count("You came. All eight of you.") == int(case in FIRST)
        assert log.count("the finale: 8 roads walked") == int(case in FIRST)
        assert log.count(hoshi_return.HOME) == {"again": 1, "resume": 1, "onsite": 2}.get(case, 0)
        for line in ("Whose road next?", "Togashi Yosai has asked the travelers"):
            assert log.count(line) == int(case in FIRST), line
        if case in (*FIRST, "again"):
            assert "[RETAIN-CHECK] D89" in log
        assert log.count("Restored 7 missing travelers") == int(case == "resume")
        if case == "resume":
            assert "Resume scene 4 on M151 after save" in log
        if case == "again":
            assert "again M151 G111 B0 N8 P104,P107,P101,P102,P103,P105,P106,P100" in rows
        if case in ("onsite", "reload"):
            assert "Resume scene" not in log and "BOT MAP M120" not in log
            assert "[RETAIN-HERE] M151 G1398=0" in log
            if case == "onsite":
                assert log.count("[RETAIN-CHECK] D89") >= 2
                assert log.count("CHOICE 2: Stay here.") == log.count("CHOICE 0: Save here.") == 1
                assert "[RETAIN-SAVE] M151" in log
        place = "M151" if case in ("onsite", "reload") else "M120"
        if case in ("again", "onsite", "reload"):
            order = "P104,P107,P101,P102,P103,P105,P106,P100"
        elif case == "hoshi":
            order = "P100,P101,P102,P103,P104,P105,P106,P107"
        else:
            order = "P104,P100,P101,P102,P103,P105,P106,P107"
        assert f"{case} {place} G111 B0 N8 {order}" in rows, rows
    print(case, rows[-1], flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--verify"]):
        for label in (CASES if sys.argv[2:] == ["all"] else sys.argv[2:]):
            (engine if sys.argv[1] == "--engine" else verify)(label)
    else:
        unittest.main()
