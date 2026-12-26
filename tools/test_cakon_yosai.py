"""Yosai at the Cakon waterfront. --engine first, return, lost, recover, party or full.

First and lost write native snapshots to the preview directory. Return and
recover load those snapshots in a temporary free slot in the test checkout.
Use lost_wall then recover_wall to exercise an unrelated inn after a reload.
"""
from itertools import product
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

from test_yosai_voice import INTRO, ACCEPT, DECLINE, FULL, PROJECT, ROOT, SPEAKER, VO, key, speech

TIGER = "A tiger eats the slowest. The slowest believe it's because they're slow. The tiger believes nothing. It's just hungry."
ARITHMETIC = "Two letters, two insults, two armies. Somebody is very good at arithmetic."
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
BOT = ROOT / "_art/preview/bot"


def active(event, met, joined, absent, party):
    flags = dict(G607=met, G608=joined, G759=absent, G1352=party)
    for i in (1, 0):
        if all(r["op"] == "==" and flags[r["lvar"]] == r["rvar"] for r in event["page"][i]["reqs"]):
            return i
    return None


class CakonYosai(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT / "data/map.json").read_bytes())

    def test_authored_and_live_site(self):
        import gen_maps as gm
        self.assertIn("M415", gm.YOSAI_MEET)
        self.assertNotIn("M416", gm.YOSAI_MEET)
        self.assertEqual(gm.YOSAI_SAYS["M415"], TIGER)
        for mid in ("M415", "M416"):
            generated = gm.make(mid)[1].ev
            shipped = self.maps[mid]["event"]
            for events in (generated, shipped):
                monks = [k for k, e in events.items() if e.get("mdlid") == "EP309"]
                self.assertEqual(monks, ["#87#"] if mid == "M415" else [])
            if mid == "M415":
                self.assertEqual(shipped["#88#"]["dest"]["mapid"], "M967")
                self.assertEqual(self.maps["M967"]["event"]["#2#"]["role"], "hotel")
                for attr in ("page", "reqs0"):
                    self.assertEqual(generated["#87#"][attr], shipped["#87#"][attr])

    def test_encounter_and_return(self):
        actor = self.maps["M415"]["event"]["#87#"]
        for args in product((False, True), repeat=4):
            self.assertEqual(active(actor, *args), None if any(args[1:]) else int(args[0]), args)
        pages = actor["page"]
        usual = self.maps["M111"]["event"]["#77#"]["page"]
        self.assertEqual(pages[0]["cmdblock"], usual[0]["cmdblock"])
        return_block = pages[1]["cmdblock"]
        self.assertEqual(return_block[1:], usual[1]["cmdblock"][1:])
        self.assertEqual(return_block[0]["text"], TIGER)
        self.assertEqual(return_block[0]["emo"], "neutral")
        index = json.loads((VO / "index.json").read_bytes())["lines"]
        for text in (TIGER, ARITHMETIC):
            pack, start, length = index[key(SPEAKER, text)]
            with (VO / f"voice{pack:02}.pak").open("rb") as f:
                f.seek(start)
                clip = f.read(length)
            self.assertTrue(clip.startswith(b"OggS") and len(clip) == length)
        lines = {mid: [c["text"] for c in speech(m)] for mid, m in self.maps.items()}
        self.assertEqual({m for m, ts in lines.items() if TIGER in ts}, {"M415"})
        self.assertEqual({m for m, ts in lines.items() if ARITHMETIC in ts}, {"M445", "M343", "M535", "M337"})


def engine(case):
    import playbot
    label = "yosai_cakon_" + case
    wall = case.endswith("_wall")
    area = "M111" if wall else "M415"
    if wall:
        assert case in ("lost_wall", "recover_wall")
        case = case.removesuffix("_wall")
    steps = ["wait 2100", CHECK]
    flags = "G1038,G1040,G1062,G1039=1"
    mid, x, z = "M415", 52, 20
    if wall:
        flags = "G014,G054,G216,G249,G254,G2511,G1927,G1928,G1227=291"
        mid, x, z = area, 23, 10
    slot_file = None
    snap = Path("tmp") / ("yosai_" + uuid.uuid4().hex + ".bin")
    write = case in ("first", "lost")
    extra = ["hear"]
    if write:
        extra.append("yosaisave " + snap.as_posix())
    party = ""
    if case == "first":
        steps += ["talkto 52 23", "until G607 38000", "wait 7700", CHECK]
    elif case in ("return", "recover"):
        origin = "first" if case == "return" else "lost"
        if wall:
            origin += "_wall"
        payload = (BOT / ("yosai_cakon_" + origin) / "state.bin").read_bytes()
        assert len(payload) > 1024
        saves = Path(playbot.TOOL) / "savedata"
        saves.mkdir(exist_ok=True)
        slot = next(n for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
        slot_file = saves / f"save{slot:03d}.bin"
        with slot_file.open("xb") as out:
            out.write(payload)
        mid, x, z, flags = "M903", 17, 11, "G000"
        extra.append(f"loadsave {slot}")
        steps.insert(0, f"untilmap {area} 24000")
        if case == "return":
            steps += ["talkto 52 23", "until G608 28500", "wait 12400", CHECK]
        else:
            extra.append("yosairecover")
            if wall:
                steps += ["goto 27 7 9800", "untilmap M101 18000", "wait 1900",
                          "goto 60 32 7400", "untilmap M111 18000", "wait 2200", CHECK]
            else:
                steps += ["goto 45 20 7600", "goto 45 25 6800", "untilmap M967 15500", "wait 1100",
                          "goto 19 6 6200", "untilmap M415 15500", "wait 2200", CHECK]
    elif case in ("party", "full"):
        # The testplay -rtparty option adds members after the initial flag
        # pass. Walk out of the inn so the active party enters the docks.
        flags += ",G607"
        party = "P107,P132" if case == "party" else "P107,P100,P101,P104"
        # Load the inn after adding the members. A direct debug spawn at
        # M967 (19,12) can start below the floor with four party members.
        mid, x, z = "M903", 17, 11
        steps = ["wait 1900", "warp M967 19 12", "untilmap M967 15500", "wait 2200",
                 "goto 19 6 6200", "untilmap M415 15500", "wait 2200", CHECK]
        if case == "full":
            # Approach from the north. The barrel at (48,24) captures Z
            # if we speak from the west side of the monk.
            steps += ["goto 52 20 6200", "talkto 52 23", "wait 19200", CHECK]
    elif case == "lost":
        flags += ",G607,G759"
    else:
        raise ValueError(case)
    try:
        _, late = playbot._launch(label, mid, x, z, steps + ["pos"], vars_=flags, lead="P100" if wall else "P107", lv="4",
                                  party=party, choice="1,0" if case == "first" else "0",
                                  extra=extra, hidden=True, quiet=True, fast=False, secs=110)
        log = (BOT / label / "log.txt").read_text(errors="replace")
        rows = re.findall(rf"\[INN-MONK\] {area} ([\d -]+)", log)
        print(area, case, rows, flush=True)
        assert not late and "BOT finished" in log
        assert not any(s in log for s in ("Exception in thread", "BOT STUCK", "NOT set", "NOT reached", "HEAR CUT"))
        # Met, joined, lost, party flag, actual members, visible doubles, page.
        fresh, back = "0 0 0 0 0 1 0", "1 0 0 0 0 1 1"
        away = "1 0 1 0 0 0 -1"
        assert rows == {"first": [fresh, back], "return": [back, "1 1 0 1 1 0 -1"],
                        "lost": [away], "recover": [away, back], "party": ["1 0 0 1 1 0 -1"],
                        "full": [back, back]}[case]
        if slot_file:
            assert "LOADSAVE done on " + area in log
        heard = re.findall(r"\[RT\] voice (-?\d+) Togashi Yosai", log)
        assert heard == {"first": INTRO + [DECLINE], "return": [key(SPEAKER, TIGER), ACCEPT],
                         "full": [key(SPEAKER, TIGER), FULL]}.get(case, []), heard
        for k in heard:
            assert "HEAR END " + k in log
        if write:
            assert "[INN-SAVE] " + area in log
            src = Path(playbot.TOOL) / snap
            (BOT / label / "state.bin").write_bytes(src.read_bytes())
            src.unlink()
    finally:
        if slot_file and slot_file.is_file() and slot_file.read_bytes() == payload:
            slot_file.unlink()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--engine":
        import onlyone
        with onlyone.lock("engine", 180):
            engine(sys.argv[2])
    else:
        unittest.main()
