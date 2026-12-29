"""Interrupted Hoshi stay. Run --engine stay, tiles and alley in that order."""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import inn_window

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS = "G100,G101,G011,G012,G013,G014,G015,G021,G1227=6,G293=7,G294=3"
INTRO = ["wait 1760", CHECK]
ASK = ["talkto 15 15"]
WAKE = [*ASK, "untilmap M106 23500", "until G1831 10600", "wait 770", CHECK]


def follow(i, x, z=16):
    steps = [f"goto {x+1} 16 12400"]
    if i < 7:
        steps.append(f"talkto {x} {z}")
    return [*steps, f"until G{1830+i} 12600", "wait 860", CHECK]


def check_clothes(log):
    clothes = [line.split() for line in re.findall(r"\[CLOTH\] (.*)", log)]
    assert clothes and len({row[-1] for row in clothes}) == 1
    assert all(row[1:3] == ["A100", "0"] for row in clothes if row[0] == "M106")
    return clothes


def run(case, steps, x=15, z=17, start="M120", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="P123", hour=13):
    import playbot
    name = "window_" + case
    target = Path("tmp") / ("roofs_" + uuid.uuid4().hex + ".bin")
    args = ["windowtrace " + case, f"clock {hour}", *extra]
    if save:
        args.append("windowsave " + save + " " + target.as_posix())
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead="P100",
                              lv="20", choice=choice, extra=args, quiet=True, hidden=True, secs=165)
    log = (OUT/name/"log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[WINDOW\] (.*)", log)]
    print(case, *rows, *re.findall(r"\[STUNT\] (.*)", log), sep="\n")
    assert not late and "BOT finished" in log
    check_clothes(log)
    assert not any(s in log for s in ("NOT set", "NOT reached", " threw ", "AN ERROR",
                                      "Exception in thread", "missing scene actor", "BOT STUCK"))
    teams = [line.split() for line in re.findall(r"\[TEAM\] (.*)", log)]
    assert len(teams) == len(rows)
    for team, row in zip(teams, rows):
        if case == "unaccompanied":
            assert team[1:] == ["0","0","0","0"] and row[-1].count("-") == 1
        else:
            assert team[1:3] == ["7","3"] and "P123" in row[-1]
            assert team[3:] == (["0","0"] if row[0]=="M106" else ["1","1"])
        if row[0] == "M106":
            assert row[7] == "22.500"
    if save:
        src = Path(playbot.TOOL)/target
        assert "[WINDOW-SAVE]" in log
        (OUT/name/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    return rows, log


def reload_game(seed, case, steps, save=None):
    import playbot
    payload = (OUT / ("window_" + seed) / "state.bin").read_bytes()
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, ["untilmap M106 28000", "wait 2670", CHECK, *steps],
                        17, 11, "M903", "G000", save=save, extra=["loadsave " + dest.stem[4:]], party="")
        assert "LOADSAVE done on M106" in log
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()


def stay():
    rows, _ = run("stay", [*INTRO, *ASK, "wait 1180", CHECK, *WAKE,
                           "shot window_stay_room", *follow(2,96,17), *follow(3,92)],
                  extra=["windowweak"], choice="1,0", save="G1833")
    assert rows[0][1] == rows[1][1] == "00000000"
    assert rows[0][-1] == rows[1][-1] != rows[2][-1]
    assert [r[2] for r in rows[2:]] == ["328","329","330"]


def tiles():
    rows, _ = reload_game("stay", "tiles", [*follow(4,67), *follow(5,44)], "G1835")
    assert rows[0][1] == "11110000" and rows[-1][1] == "11111100"


def alley():
    rows, _ = reload_game("tiles", "alley", [*follow(6,32), *follow(7,18), "goto 12 16 7600",
                                             "untilmap M105 15600", "wait 1830", CHECK])
    assert rows[-1][0] == "M105" and rows[-1][2] == "9"
    assert rows[-1][3:6] == ["M105","75.0","11.0"]


def unaccompanied():
    # Refuse Gonta's bout and take the free room without recruiting anybody.
    # Play continuously into the older coast road and through the cave entrance.
    import test_night_road as road
    steps = ["wait 3800", CHECK, *WAKE, *follow(2,96,17), *follow(3,92), *follow(4,67),
             *follow(5,44), *follow(6,32), *follow(7,18), "goto 12 16 7600",
             "untilmap M105 15600", "wait 1830", CHECK, road.CHECK,
             "goto 150 22 11400", "wait 580", road.CHECK, "goto 130 22 12600",
             "wait 640", road.CHECK, *road.EGGS, *road.MEET, *road.TAKE,
             "shot window_unaccompanied_cave_approach", "goto 96 25 5800", *road.CAVES]
    flags = "G100,G101,G011,G012,G013,G014,G016,G021,G1227=6"
    rows, log = run("unaccompanied", steps, flags=flags, party="")
    assert [r[2] for r in rows] == ["6","328","329","330","330","331","331","9","9"]
    assert rows[-1][0] == "M105"
    night = [s.split() for s in re.findall(r"\[NIGHT\] (.*)", log)]
    assert [r[2] for r in night] == ["9","324","325","326","327","7","7"]
    assert night[-1][0] == "M130" and night[-1][1] == "11101"
    assert log.count("Who's the big man?") == log.count("Scout-who-fights-at-night!") == 1
    clothes = check_clothes(log)
    assert clothes[0][1:] == clothes[-1][1:] and clothes[-1][1:3] == ["A173","1"]


def midnight():
    rows, _ = run("midnight", [*INTRO, *WAKE], hour=23)
    assert rows[0][6] == "0" and rows[-1][6] == "1"


def returned():
    rows, _ = run("returned", [*INTRO, *ASK, "wait 7400", CHECK],
                  flags=FLAGS+",G022,G024,G049,G051,G1227=10", hour=3)
    assert rows[-1][0]=="M120" and rows[-1][6]=="1" and int(float(rows[-1][7]))==6
    assert rows[0][3:6]==rows[-1][3:6]==["M123","8.5","6.0"]



class Window(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((PROJECT/"data/map.json").read_bytes())

    def test_gates_and_reinstall(self):
        events = self.maps["M106"]["event"]
        flags = json.loads((PROJECT/"data/gvar.json").read_bytes())
        maps = {k:deepcopy(self.maps[k]) for k in ("M120","M106","M105")}
        inn_window.apply(maps, flags)
        self.assertEqual(maps["M106"]["event"], events)
        self.assertEqual(maps["M120"], self.maps["M120"])
        self.assertEqual(tuple(json.loads((ROOT/"tools/_objectives.json").read_bytes())[327:331]),
                         inn_window.OBJECTIVES)
        for step in range(8):
            def active(event):
                return all(g["rvar"] == (int(g["lvar"][1:]) <= 1830+step) for g in event["reqs0"])
            current = [k for k,e in events.items() if active(e)]
            self.assertEqual([k for k in current if events[k]["mdlid"]=="CE000"], [f"#{step+1}#"])
            self.assertEqual(len(current), 2 if step<7 else 1)
        self.assertTrue((PROJECT/"data/mapdata/M106.bw").is_file())
        self.assertEqual(events["#8#"]["page"][0]["cmdblock"][-1]["dest"]["mapid"], "M105")

    def test_regenerate(self):
        import shutil
        import tempfile
        from unittest.mock import patch
        import gen_maps
        maps = {"M105": deepcopy(self.maps["M105"]), "M120":{"event":gen_maps.make("M120")[1].ev}}
        with tempfile.TemporaryDirectory() as tmp, patch.object(gen_maps,"HERE",tmp),patch.object(gen_maps,"PROJ",tmp):
            (Path(tmp)/"plugin/rokugan").mkdir(parents=True)
            shutil.copyfile(ROOT/"tools/_objectives.json", Path(tmp)/"_objectives.json")
            gen_maps.objective_pass(maps)
        options = maps["M120"]["event"]["#2#"]["page"][2]["cmdblock"][1]
        old, cancel = deepcopy(options["cmdblocks"])
        inn_window.apply(maps,{})
        self.assertEqual(cancel, options["cmdblocks"][1])
        self.assertEqual(old[:8], options["cmdblocks"][0][:8])
        self.assertEqual([c for c in old if c["cmd"] == "cmd_showmsg"],
            [c for e in maps["M106"]["event"].values() for c in e["page"][0]["cmdblock"]
             if c["cmd"]=="cmd_showmsg"])
        self.assertEqual(maps["M106"]["event"]["#8#"]["page"][0]["cmdblock"],
                         [inn_window.setv("G1838",False),old[-1]])

if __name__ == "__main__":
    if sys.argv[1:2] == ["--engine"]:
        {"stay": stay, "tiles": tiles, "alley": alley,
         "midnight": midnight, "returned": returned, "unaccompanied": unaccompanied}[sys.argv[2]]()
    else:
        unittest.main()
