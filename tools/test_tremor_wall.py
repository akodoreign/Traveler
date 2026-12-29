"""Egg Cave return, independent of the web shrine and the altar.

python tools/test_tremor_wall.py
python tools/test_tremor_wall.py --engine walk decline old absent member guide
python tools/test_tremor_wall.py --check walk decline old absent member guide

Run --engine only on the complete game bench. No save slots or player files.
'walk' follows the post-collapse path from the coast at normal speed, then
revisits the wall after a map change. 'rear' starts at the same wall.
"""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
import re
import sys
import unittest

from test_nezumi_guards import load, messages, PROJECT, ROOT


NEST = [(61, 8), (77, 11), (98, 13), (120, 13), (123, 14), (124, 21),
        (124, 30), (116, 30), (111, 31), (110, 38), (108, 40), (97, 38),
        (75, 38), (68, 41), (68, 46)]
PAINTED = [(61, 5), (59, 13), (54, 13), (40, 13), (39, 18), (43, 19),
           (44, 22), (44, 24), (43, 24)]
CASES = {"M130": (5, 12), "M131": (9, 10, 16), "M132": (10,)}
SQUEAK = 'W = ::rpgvar["G1342"] || (::rpgvar["G024"] && !::rpgvar["G049"]);'


def met(reqs, flags):
    return all(test["op"] == "==" and flags.get(test["lvar"], False) == test["rvar"]
               for test in (reqs or []))


def run_page(event, flags, choice=0):
    """Walk exported conditions (including the archive's nested choices)."""
    trace = []

    def run(commands):
        for c in commands:
            cmd = c["cmd"]
            trace.append(c)
            if cmd == "cmd_if":
                blocks = c["cmdblocks"]
                if met(c["reqs"], flags):
                    run(blocks[0])
                elif len(blocks) == 2:
                    run(blocks[1])
            elif cmd == "cmd_choices":
                run(c["cmdblocks"][choice])
            elif cmd == "cmd_script":
                assert c["code"] == SQUEAK
                flags["W"] = flags.get("G1342", False) or (
                    flags.get("G024", False) and not flags.get("G049", False))
            elif cmd == "cmd_compute":
                assert c["op"] == "="
                flags[c["lvar"]] = c["rvar"]
            elif cmd not in ("cmd_showmsg", "cmd_battle1", "cmd_itemop", "cmd_wait", "cmd_snd"):
                raise AssertionError(c)

    assert met(event.get("reqs0"), flags)
    page = next(p for p in reversed(event["page"]) if met(p["reqs"], flags))
    run(page["cmdblock"])
    return trace


def rewards(trace):
    return [(c["itemid"], c["num"], c["op"]) for c in trace if c["cmd"] == "cmd_itemop"]


def cast(trace):
    return [c["name"] for c in trace if c["cmd"] == "cmd_showmsg" and c["name"]]


CHEST = [("I104", 2, 0), ("W102", 1, 0)]
OBJECTS = [("I110", 1, 0), ("I111", 1, 0), ("I112", 1, 0)]


class Return(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        cls.world = load(PROJECT / "data/map.json")
        cls.source = {m: gen_maps.make(m) for m in CASES}

    def event(self, mid, num):
        return self.world[mid]["event"][f"#{num}#"]

    def test_source_and_export(self):
        acting = load(ROOT / "tools/bust_emotions.json")
        for mid, ids in CASES.items():
            for num in ids:
                event = self.event(mid, num)
                fresh = deepcopy(self.source[mid][1].ev[f"#{num}#"])
                for line in messages(fresh):
                    mood = acting.get(line["name"] + "\t" + line["text"])
                    if mood:
                        line.setdefault("emo", mood)
                for key in ("pos", "page", "mdlid"):
                    self.assertEqual(fresh[key], event[key], (mid, num, key))

    def test_archive_wall_shrine_in_both_orders(self):
        items = load(PROJECT / "data/item.json")
        self.assertEqual([items[i]["name"] for i in ("I171", "I104")], ["Scroll: Tremor", "Jade Dust"])
        self.assertEqual(load(PROJECT / "data/weapon.json")["W102"]["name"], "Kozuka")
        wall, shrine = self.event("M131", 10), self.event("M293", 3)
        for first in (True, False):
            flags = {"G1324": True}
            self.assertFalse(rewards(run_page(wall, flags)))
            self.assertEqual(rewards(run_page(self.event("M285", 23), flags)), [("I171", 1, 0)])
            self.assertTrue(flags["G632"])
            order = [(wall, CHEST), (shrine, [("I104", 4, 0)])]
            for obj, expected in order if first else reversed(order):
                self.assertEqual(rewards(run_page(obj, flags)), expected)
                self.assertEqual(rewards(run_page(obj, flags)), [])
            self.assertTrue(all(flags[k] for k in ("G632", "G056", "G677")))

    def test_wall_prior_saves_and_decline(self):
        wall = self.event("M131", 10)
        self.assertEqual(wall["pos"][:3], [42, 3, 26])
        self.assertEqual([p["trigger"] for p in wall["page"]], [1, 1])
        for known, haruki, natsu, old, web, decline in product((False, True), repeat=6):
            flags = dict(G632=known, G1324=haruki, G1320=natsu, G056=old, G677=web)
            trace = run_page(wall, flags, int(decline))
            offered = known and haruki and not old
            claimed = offered and not decline
            self.assertEqual(any(c["cmd"] == "cmd_choices" for c in trace), offered)
            self.assertEqual(rewards(trace), CHEST if claimed else [])
            self.assertEqual([c["sndid"] for c in trace if c["cmd"] == "cmd_snd"],
                             ["SE111", "SE102"] if claimed else [])
            self.assertEqual(cast(trace), ["Hiruma Natsuko"] if natsu and not old and not known else [])
            self.assertEqual(any("Bring Isawa" in c.get("text", "") for c in trace),
                             known and not old and not haruki)
            self.assertEqual((flags["G632"], flags["G677"], flags["G056"]), (known, web, old or claimed))
            # Revisit with both roads complete and the spell and caster now present.
            saved = json.loads(json.dumps(flags))
            saved.update(G632=True, G1324=True, G049=True)
            self.assertEqual(rewards(run_page(wall, saved)), [] if old or claimed else CHEST)
            self.assertFalse(rewards(run_page(wall, saved)))
            self.assertTrue(saved["G056"])

    def test_guide_departure_and_return_in_party(self):
        for guide, gone, member, natsu in product((False, True), repeat=4):
            flags = dict(G024=guide, G049=gone, G1342=member, G1320=natsu)
            attended = member or (guide and not gone)
            for mid in CASES:
                event = self.event(mid, 3)
                self.assertEqual(event["mdlid"], "EP351")
                self.assertEqual(met(event["reqs0"], flags), attended and not member)
            n = ["Hiruma Natsuko"] if natsu else []
            s = ["Squeak"] if attended else []
            for mid, num, flag, grant, battle, actors in (
                ("M130", 5, "G040", OBJECTS, [], s + (n+s if attended and natsu else [])),
                ("M130", 12, "G041", [], [7], (["Nezumi Warrior"] if attended else []) +
                    (n+s+n if attended and natsu else [])),
                ("M131", 9, "G058", [], [], n+s),
                ("M131", 16, "G042", [], [8], s),
            ):
                event = self.event(mid, num)
                trace = run_page(event, flags)
                self.assertEqual(cast(trace), actors)
                self.assertEqual(rewards(trace), grant)
                self.assertEqual([c["gid"] for c in trace if c["cmd"] == "cmd_battle1"], battle)
                self.assertTrue(flags[flag])
                again = run_page(event, flags)
                self.assertFalse(cast(again) or rewards(again) or any(c.get("gid") for c in again))

    def test_armour_warning_before_meeting_only(self):
        event = self.event("M132", 10)
        for state in product((False, True), repeat=5):
            flags = dict(zip(("G1840", "G1842", "G048", "G049", "G050"), state))
            trace = run_page(event, flags)
            self.assertEqual(cast(trace), [] if any(state) else ["Nezumi Warrior"])
            self.assertEqual([c["gid"] for c in trace if "gid" in c], [9])
            self.assertTrue(flags["G044"])
            self.assertFalse(any(c.get("gid") for c in run_page(event, flags)))

    def test_coast_to_wall(self):
        import numpy as np
        from walkcheck import floors
        flags = dict(G024=True, G049=True, G054=True, G1234=True, G1238=True, G1324=True, G632=True)
        self.assertFalse(met(self.event("M102", 89)["reqs0"], flags))
        for mid, num, dest in (("M102", 11, "M130"), ("M130", 89, "M131"), ("M131", 93, "M130")):
            door = self.event(mid, num)
            self.assertTrue(met(door.get("reqs0"), flags))
            self.assertEqual(door["dest"]["mapid"], dest)
        self.assertEqual(self.event("M130", 1)["page"][0]["cmdblock"][0]["dest"]["mapid"], "M102")
        for mid, route in (("M130", NEST+[(68, 50)]), ("M131", PAINTED)):
            f, b = floors(self.source[mid][0])
            for start, end in zip(route, route[1:]):
                x, z = np.linspace(start, end, 250).round().astype(int).T
                self.assertTrue(np.all((f[z,x] == 3) & ~b[z,x]), (mid, start, end))
        self.assertEqual(rewards(run_page(self.event("M131", 10), flags)), CHEST)

    def test_wall_scenery(self):
        from egg_calcite import tremor_wall
        cave = load(PROJECT / "resource/native_environment/index.json")["M131"]
        rebuilt = deepcopy(cave)
        tremor_wall(rebuilt)
        self.assertEqual(rebuilt, cave)
        for opened in (False, True):
            visible = [row["pose"] for row in cave["storyPlacements"]
                       if any(t["lvar"] == "G056" for t in row["reqs"]) and met(row["reqs"], {"G056": opened})]
            self.assertEqual([v[0] for v in visible], ["coffer_base", "coffer_lid", "ryozo_shard", "ryozo_shard"]
                             if opened else ["ryozo_slab", "ryozo_slab", "ryozo_shard"])
            if opened:
                self.assertEqual(visible[0][1:], visible[1][1:])


CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
START = "G100,G101,G011,G012,G013,G014,G015,G021,G022,G024,G057"
AFTER = ",G041,G042,G043,G044,G045,G047,G048,G049,G051,G053,G054,G058,G1227=11,G1234,G1238"
CACHE = ("guide", "absent", "member")
WALL = ("walk", "rear", "decline", "missing", "unknown", "old")
GATES = {"patrol": ("M130", 65, "G041"), "shaman": ("M132", 61, "G044")}
REFERENCES = {"-1014436109", "452352223", "-891643173", "-932619879", "-1382505310",
              "-1707706881", "940882625", "-693301524", "246305120"}


def plan(case, name):
    shot = "shot " + name + "_scene"
    steps = ["wait 2350", CHECK]
    flags = START
    party = ""
    if case in CACHE:
        pos = ("M130", 63, 18)
        if case != "guide":
            flags += AFTER
        if case == "member":
            party = "P122"
        steps += ["talkto 63 20", "until G040 41000", "wait 1440", shot, CHECK,
                  "talkto 63 20", "wait 5600", CHECK]
    elif case in GATES:
        mid, x, flag = GATES[case]
        pos = (mid, x-3, 28)
        flags += ",G040,G058" + (",G049,G051" if case == "patrol" else ",G041,G042,G043,G1840,G1841,G1842")
        steps += [f"goto {x}.5 30.5 2350", "until " + flag + " 12000", "wait 1200",
                  shot, "wait 7300", "vars " + flag]
    elif case in WALL:
        pos = ("M131", 43, 24)
        flags += AFTER + ",G040"
        if case != "unknown":
            flags += ",G632"
        if case in ("rear", "walk"):
            flags += ",G1363,G677"
            party = "P101,P102,P103,P104"
        elif case == "old":
            flags += ",G056"
        elif case == "decline":
            party = "P104"
        if case == "walk":
            def walk(points):
                return [f"goto {x+.5} {z+.5} 13900" for x, z in points[1:]]
            pos = ("M102", 97, 25)
            steps += ["goto 96 32 9900", "untilmap M130 15400", "wait 1880", CHECK,
                      *walk(NEST), "hold up 1040", "untilmap M131 13500", "wait 1880",
                      *walk(PAINTED), "wait 500", CHECK]
        steps += ["shot " + name + "_before", "talkto 42 26"]
        if case in ("walk", "rear"):
            steps += ["until G056 35000", "wait 4400", shot, CHECK,
                      "warp M130 68 45", "untilmap M130 14000", "wait 1650", CHECK,
                      "warp M131 43 24", "untilmap M131 14000", "wait 1980",
                      "talkto 42 26", "wait 4800", CHECK]
        elif case == "decline":
            steps += ["wait 10900", CHECK, "answer 0", "talkto 42 26", "until G056 35000",
                      "wait 4800", shot, CHECK]
        else:
            steps += ["wait 15700", shot, CHECK]
    else:
        raise ValueError(case)
    return pos, steps+["wait 680"], flags, party


def engine(case, check):
    name = "tremor_" + case
    (mid, x, z), steps, flags, party = plan(case, name)
    if not check:
        import playbot
        _, late = playbot.launch(name, mid, x, z, steps, vars_=flags, party=party,
                                 choice="1,0" if case == "decline" else "0",
                                 lead="P100", lv="38", hidden=True, quiet=True, fast=False,
                                 secs=280 if case == "walk" else 140, extra=["hear", "tank", "clock 14"])
        assert not late, case
    folder = ROOT / "_art/preview/bot" / name
    log = (folder / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (folder / (name + "_scene.png")).is_file()
    assert not any(s in log for s in ("AN ERROR", " threw ", "BOT STUCK", "NOT set", "NOT reached",
                                      "[RT] voice:", "missing scene actor", "missing story model"))
    rows = [s.split() for s in re.findall(r"\[WALL\] (.*)", log)]
    assert len(rows) == steps.count(CHECK), rows
    a, b = rows[0], rows[-1]
    delta = [int(y)-int(x) for x, y in zip(a[5:], b[5:])]
    heard = []
    if case in CACHE:
        assert a[1][4] == "0" and b[1][4] == "1" and rows[1][5:] == b[5:]
        assert delta == [0, 0, 1, 1, 1], rows
        assert (a[3] == "1") == (case == "guide"), rows
        assert ("P122" in a[2]) == (a[1][6] == "1") == (case == "member"), rows
        if case != "absent":
            heard = ["-891643173", "-932619879", "-1382505310"]
    elif case in GATES:
        assert "BOT var " + GATES[case][2] + " = true" in log
    else:
        claim = case in ("walk", "rear", "decline")
        assert delta == ([2, 1, 0, 0, 0] if claim else [0]*5), rows
        assert b[0] == "M131" and (b[1][0] == "1") == (claim or case == "old"), rows
        assert b[1][1:3] == a[1][1:3]
        assert all(row[4] == ("4" if row[1][0] == "1" else "3") for row in rows if row[0] == "M131"), rows
        if case == "decline":
            assert a[5:] == rows[1][5:] and rows[1][1][0] == "0"
        if case in ("walk", "rear"):
            assert rows[-3][5:] == b[5:] and rows[-2][0] == "M130"
            assert b[1][3] == "1" and b[2].split("-")[5] == "P104", rows
        if case == "walk":
            assert [r[0] for r in rows[:3]] == ["M102", "M130", "M131"], rows
        if case != "old":
            heard = ["-1014436109"] * (2 if case == "decline" else 1)
        if case == "unknown":
            heard.append("452352223")
    for tag in ("SAY", "END", "CUT"):
        actual = [k for k in re.findall("HEAR " + tag + r" (-?\d+)", log) if k in REFERENCES]
        assert actual == ([] if tag == "CUT" else heard), (case, tag, actual, heard)
    print(case, rows, "complete")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or (*WALL, *CACHE, *GATES):
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
