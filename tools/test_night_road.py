"""Run --engine trail then case then return. Other probes are independent."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import night_road

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
OUT = ROOT / "_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS = "G100,G101,G012,G013,G014,G015,G021,G022,G1227=9"
INTRO = ["wait 2100", CHECK]
EGGS = ["goto 104 25 12000", "wait 590", CHECK]
MEET = ["goto 99 25 18200", "until G1830 12500", "wait 1080", CHECK]
TAKE = ["talkto 98 26", "until G024 15800", "wait 1000", CHECK]
CAVES = ["goto 96 32 9900", "untilmap M130 15400", "wait 1880", CHECK]
DAY = ["goto 61 2 8200", "untilmap M102 15400", "wait 2380", CHECK]
CRATE = ["goto 84 25 9200", "talkto 83 25", "until G2401 10900", "wait 960", CHECK,
         "goto 97 25 9600", "wait 610", CHECK]


def run(case, steps, x=156, z=22, flags=FLAGS, save=None, start="M105", extra=(), party=""):
    import playbot
    name = "road_" + case
    out = OUT / name
    path = Path("tmp") / ("road_" + uuid.uuid4().hex + ".bin")
    args = ["clock 22", "roadtrace " + case, *extra]
    if save:
        args.append("roadsave " + save + " " + path.as_posix())
    _, late = playbot._launch(name, start, x, z, steps + ["wait 580"], choice="0,0,0",
                              vars_=flags, party=party, lead="P100", lv="25",
                              extra=args, quiet=True, hidden=True, secs=220)
    log = (out / "log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[NIGHT\] (.*)", log)]
    print(case, *rows, *re.findall(r"\[TUBE\] (.*)", log), sep="\n")
    if save:
        src = Path(playbot.TOOL) / path
        assert "[NIGHT-SAVE]" in log
        (out / "state.bin").write_bytes(src.read_bytes())
        src.unlink()
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("NOT set", "NOT reached", " threw ", "AN ERROR",
                                      "Exception in thread", "missing scene actor", "BOT STUCK"))
    assert all(r[7] == "0" and r[6].count("-") <= 1 for r in rows)
    return rows, log


def reload_game(seed, case, steps, save=None):
    import playbot
    payload = (OUT / ("road_" + seed) / "state.bin").read_bytes()
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, ["untilmap M105 28000", "wait 2660", CHECK, *steps],
                        17, 11, "G000", save=save, start="M903", extra=["loadsave " + dest.stem[4:]])
        assert "LOADSAVE done on M105" in log
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()


def trail():
    steps = [*INTRO, "goto 150 22 11400", "wait 580", CHECK, "goto 130 22 12600",
             "wait 640", CHECK, *EGGS, *MEET, "shot road_trail_case"]
    rows, log = run("trail", steps, save="G1830")
    assert [r[1:3] for r in rows] == [["00000", "9"], ["10000", "324"], ["11000", "325"],
                                       ["11100", "326"], ["11110", "327"]]
    assert [r[4:6] for r in rows] == [["75.0", "11.0"], ["65.0", "11.0"], ["52.0", "12.5"],
                                       ["48.5", "12.5"], ["49.0", "13.0"]]
    assert rows[-1][6] == "rat-84" and "Who's the big man?" not in log
    assert "[TUBE] trail 1" in log and "[TUBE] cliff 1" in log
    assert "[TUBE] show 1 49.000 2.160 13.000" in log


def case():
    rows, log = reload_game("trail", "case", [*CRATE, *TAKE], "G024")
    assert all(r[1:3] == ["11110", "327"] for r in rows[:-1])
    assert rows[-1][1:7] == ["11101", "7", "M105", "48.0", "16.0", "rat"]
    assert rows[-1][8:10] == ["1", "1"]
    assert "Scout-who-fights-at-night!" not in log and log.count("Who's the big man?") == 1
    assert "[TUBE] check 1" in log and "[TUBE] lead 0" in log


def back():
    rows, log = reload_game("case", "back", [*CAVES, *DAY, *CAVES])
    assert [r[0] for r in rows] == ["M105", "M130", "M102", "M130"]
    assert all(r[1] == "11101" and r[8:10] == ["1", "1"] for r in rows)
    assert rows[1][6] == rows[-1][6] == "rat-3"
    assert rows[2][3:6] == ["M102", "48.0", "16.0"]
    assert "Who's the big man?" not in log


def skipped():
    rows, log = run("skipped", [*INTRO, *EGGS, *MEET, "goto 130 22 14200", CHECK,
                                "goto 150 22 12500", CHECK, "goto 99 25 22000", *TAKE, *CAVES], 110, 23)
    assert [r[1] for r in rows] == ["00000", "00100", "00110", "01110", "11110", "11101", "11101"]
    assert rows[1][6] == "rat-83" and all(r[2] == "327" for r in rows[2:5])
    assert log.count("Who's the big man?") == log.count("Scout-who-fights-at-night!") == 1


def legacy():
    rows, log = run("legacy", [*INTRO, *CAVES, *DAY, *CAVES], 97, 25, FLAGS + ",G024,G1227=7")
    assert rows[0][1:7] == ["00001", "7", "M105", "48.0", "16.0", "rat"]
    assert rows[2][3:6] == ["M102", "48.0", "16.0"]
    assert "Scout-who-fights-at-night!" not in log


def party():
    rows, log = run("party", [*INTRO, *MEET, *TAKE, *CAVES], 105, 25,
                    FLAGS + ",G027,G1342", party="P122")
    assert all(r[6] == "rat" and "P122" in r[10] for r in rows)
    assert rows[-1][0] == "M130"


def commands(root):
    if isinstance(root, list):
        for value in root:
            yield from commands(value)
    elif isinstance(root, dict):
        if "cmd" in root:
            yield root
        for value in root.values():
            yield from commands(value)


class NightRoad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT/"data/map.json").read_bytes())
        cls.events = cls.maps["M105"]["event"]

    def test_install(self):
        maps = {"M105": {"event": deepcopy(self.events)}}
        flags = json.loads((PROJECT/"data/gvar.json").read_bytes())
        night_road.apply(maps, flags)
        self.assertEqual(maps["M105"]["event"], self.events)
        self.assertFalse(flags["G1830"]["defval"])
        self.assertEqual(tuple(json.loads((ROOT/"tools/_objectives.json").read_bytes())[323:327]),
                         night_road.OBJECTIVES)
        del maps["M105"]["event"]["#82#"]
        with self.assertRaises(ValueError):
            night_road.apply(maps, flags)

    def test_rebuild(self):
        import tempfile
        import shutil
        from unittest.mock import patch
        import gen_maps
        events = gen_maps.make("M105")[1].ev
        maps = {"M105": {"event": events}}
        with tempfile.TemporaryDirectory() as root, patch.object(gen_maps,"HERE",root), patch.object(gen_maps,"PROJ",root):
            (Path(root)/"plugin/rokugan").mkdir(parents=True)
            shutil.copyfile(ROOT/"tools/_objectives.json", Path(root)/"_objectives.json")
            gen_maps.objective_pass(maps)
        untouched = {k: deepcopy(v) for k,v in events.items() if int(k[1:-1]) >= 8}
        def speech(*ids):
            return [c for n in ids for c in commands(events[f"#{n}#"]) if c["cmd"] == "cmd_showmsg"]
        before = speech(7)
        night_road.apply(maps, {})
        self.assertEqual(before, speech(7, 82))
        for k, v in untouched.items():
            self.assertEqual(v, events[k])
        self.assertEqual(events["#8#"], self.events["#8#"])
        self.assertEqual(events["#81#"], self.events["#81#"])
        self.assertEqual(set(events), set(self.events))
        self.assertFalse(any(c.get("itemid") == "I112" for c in commands(events)))

    def test_detours(self):
        from itertools import product
        enter = self.events["#8#"]
        for mask in product((False, True), repeat=6):
            flags = dict(zip(("G025", "G026", "G027", "G1830", "G024", "G1342"), mask))
            def active(gates):
                return all(flags[gate["lvar"]] == gate["rvar"] for gate in gates)
            actors = [e for e in self.events.values() if e.get("mdlid") == "EP351" and active(e["reqs0"])]
            self.assertEqual(len(actors), int(not (flags["G024"] or flags["G1342"])), flags)
            if actors and (flags["G026"] or flags["G027"] or flags["G1830"]):
                self.assertLessEqual(actors[0]["pos"][0], 97)
            self.assertEqual(active(enter["reqs0"]), flags["G024"])
            self.assertEqual(active(self.events["#82#"]["reqs0"]), flags["G1830"] and not flags["G024"])
        self.assertEqual(enter["dest"], self.maps["M102"]["event"]["#11#"]["dest"])
        self.assertEqual(enter["dest"]["mapid"], "M130")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--engine"]:
        {"trail": trail, "case": case, "return": back, "skipped": skipped,
         "legacy": legacy, "party": party}[sys.argv[2]]()
    else:
        unittest.main()
