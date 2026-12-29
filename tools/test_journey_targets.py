"""Run --engine stockade then reload to resume after declining a wave."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
OUT = ROOT / "_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
GATES = "G1800,G1801,G1162,G1172,G1244=11"
WON = GATES + ",G1170," + ",".join(f"G{i}" for i in range(1163,1170))
FOREST = WON + ",G1178,G1179,G1180,G1181,G1183,G1184"


def run(case, mid, x, z, flags, steps, choice="0", save=False, extra=()):
    import playbot
    name = "journey_" + case
    target = Path("tmp") / ("journey_" + uuid.uuid4().hex + ".bin")
    args = list(extra)
    if save:
        args.append("journeysave " + target.as_posix())
    _, late = playbot._launch(name, mid, x, z, ["wait 3660", *steps, "wait 480"],
                              vars_=flags, lead="P100", lv="42", choice=choice,
                              extra=args, quiet=True, hidden=True, secs=110)
    log = (OUT/name/"log.txt").read_text(errors="replace")
    rows = [s.split() for s in re.findall(r"\[JOURNEY\] (M.*)", log)]
    print(case, rows)
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("NOT set","NOT reached"," threw ","AN ERROR",
                                       "Exception in thread","BOT STUCK","compile error"))
    if save:
        src = Path(playbot.TOOL) / target
        assert "[JOURNEY] saved" in log
        (OUT/name/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    return rows, log


def stockade():
    rows, log = run("stockade","M445",115,21,GATES,
                    ["talkto 115 19","wait 1250",CHECK,"shot journey_stockade_gate"],
                    choice="2",save=True)
    assert "stockade gate" in log
    assert rows == [["M445","11","M445","57.5","9.5","1","0","0"]]


def reload():
    import playbot
    data = (OUT/"journey_stockade/state.bin").read_bytes()
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(p for i in range(90,97) if not (p := saves/f"save{i:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(data)
    try:
        rows, log = run("reload","M903",17,11,"G000",
                        ["untilmap M445 28000","wait 2400",CHECK,"talkto 115 19",
                         "wait 1350",CHECK],choice="2",extra=["loadsave " + dest.stem[4:]])
        assert "LOADSAVE done on M445" in log and "stockade gate" in log
        assert rows == [["M445","11","M445","57.5","9.5","1","0","0"]] * 2
    finally:
        if dest.exists() and dest.read_bytes() == data:
            dest.unlink()


def glade():
    rows, log = run("glade","M452",88,21,FOREST+",G1187",
                    [CHECK,"talkto 88 19","wait 1400",CHECK,"shot journey_glade_exit"],choice="1")
    assert "Empress waits" in log
    assert rows == [["M452","11","M453","23.0","6.0","0","1","1"]] * 2


def wave7():
    rows, log = run("wave7","M445",115,21,GATES + ",G1163,G1164,G1165,G1166,G1167,G1168",
                    ["talkto 115 19","wait 1400",CHECK,"shot journey_wave7_gate"],choice="2")
    assert "Wave 7 of seven" in log and "Wave 7 of 7 is approaching" in log
    assert rows == [["M445","11","M445","57.5","9.5","1","0","0"]]


def forest():
    rows, log = run("forest","M445",115,21,WON,
                    [CHECK,"talkto 115 19","untilmap M446 27000","wait 2200",CHECK])
    assert [r[:5] for r in rows] == [[m,"11","M446","33.0","9.5"] for m in ("M445","M446")]


def clearing():
    rows, log = run("clearing","M452",49,19,FOREST,
                    [CHECK,"goto 54 19 9000","until G1187 26000","wait 4300",CHECK])
    assert rows == [["M452","11","M452","27.0","9.5","1","0","0"],
                    ["M452","11","M453","23.0","6.0","0","1","1"]]


def depart(tid):
    # The boss map is reachable but unvisited. Decline once, then go.
    x, dest, goal = {12:(101,"M457","M463"), 13:(107,"M491","M464")}[tid]
    talk = f"talkto {x} 17"
    rows, _ = run(f"depart{tid}", "M445", x, 19, GATES.replace("=11", f"={tid}"),
                  [CHECK, talk, "wait 1320", CHECK, talk, f"untilmap {dest} 28500",
                   "wait 2600", CHECK],choice="1,0")
    assert rows[:2] == [["M445",str(tid),"M445",str(x/2),"8.5","1","0","0"]] * 2
    assert rows[-1][:3] == [dest,str(tid),goal]


def hiro():
    rows, log = run("hiro","M418",69,23,"G1043,G1045,G1047,G1048,G1054,G1800,G1801,G1244=14",
                    [CHECK,"shot journey_hiro_village","talkto 69 21","until G1802 15000","wait 1200",CHECK])
    assert "loud tonight" in log and "Meet Hiro at the old well" in log
    assert rows[0][:6] == ["M418","14","M418","34.5","10.5","1"]
    assert rows[1][:5] == ["M418","14","M421","44.5","9.0"]


def well():
    rows, log = run("well","M421",89,20,"G1054,G1800,G1801,G1802,G1244=14",
                    [CHECK,"talkto 89 18","wait 1500",CHECK],choice="1")
    assert "guarding it" in log
    assert [row[:6] for row in rows] == [["M421","14","M421","44.5","9.0","1"]] * 2


def garden():
    rows, log = run("garden","M615",70,32,"G1800,G1801,G1244=15",
                    [CHECK,"talkto 70 30","until G1804 17000","wait 1720",CHECK])
    assert "Akuro taught me" in log
    assert rows[0][:6] == ["M615","15","M615","35.0","15.0","1"]
    assert rows[-1][5] == "0"


class JourneyTargets(unittest.TestCase):
    def test_common_destination(self):
        from gen_maps import _move_ifs, flag
        def portal(mid):
            return {"cmd": "cmd_mapmove", "dest": {"mapid": mid}}
        def branch(g, yes, no):
            return {"cmd": "cmd_if", "reqs": [flag(g)], "cmdblocks": [yes, no]}
        stop = portal("M453")
        left = branch("G1187", [stop], [])
        nested = branch("G1197", [left], [left])
        self.assertEqual(_move_ifs([nested], "M453"), [flag("G1187")])
        different = branch("G1197", [left], [portal("M452")])
        self.assertEqual(_move_ifs([different], "M453"), [flag("G1197"), flag("G1187")])
        self.assertIsNone(_move_ifs([different], "M421"))

    def test_hiro_stands_clear_of_the_fire(self):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        events = maps["M418"]["event"]
        hiro = events["#500#"]
        self.assertEqual(hiro["mdlid"], "EP1125")
        self.assertEqual(hiro["pos"], [69, 4, 21, 2])
        self.assertEqual(events["#6#"]["pos"], [72, 4, 23, 2])
        flame = events["#4#"]
        self.assertEqual(flame["mdlid"], "EP355")
        dx, dz = (hiro["pos"][i] - flame["pos"][i] for i in (0, 2))
        self.assertGreater(dx*dx + dz*dz, 16)
        plug = PROJECT / "plugin/rokugan"
        self.assertIn('["M418", 34.5, 10.5, [["G1802"', (plug/"RokuganMarkerData.sk").read_text("utf8"))

    def test_installed_exits(self):
        from gen_maps import _move_ifs, flag
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        data = (PROJECT / "plugin/rokugan/RokuganMarkerData.sk").read_text("utf8")
        for mid, idx, dest, need in (("M452",6,"M453",[]), ("M459",3,"M458",[]),
                                     ("M221",3,"M494",[{"lvar":"G1399","op":"==","rvar":5}])):
            event = maps[mid]["event"][f"#{idx}#"]
            self.assertEqual(_move_ifs(event["page"][0]["cmdblock"],dest),need)
        self.assertEqual(maps["M452"]["event"]["#6#"]["reqs0"], [flag("G1187")])
        self.assertIn('["M452>M453"] = [[["G1187", "==", true]]]', data)
        self.assertIn('["M221>M494"] = [[["G1399", "==", 5]]]', data)
        self.assertIn('["M458", 31.0, 1.0, 31.0, 0.5]', data.split("M459 = ",1)[1].splitlines()[0])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--engine"]:
        {"stockade": stockade, "reload": reload, "glade": glade,
         "wave7": wave7, "forest": forest, "clearing": clearing,
         "depart12": lambda: depart(12), "depart13": lambda: depart(13),
         "hiro": hiro, "well": well, "garden": garden}[sys.argv[2]]()
    else:
        unittest.main()
