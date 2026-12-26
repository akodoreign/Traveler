"""Native checkpoints on the shrine road. Run --engine all in order.

down fetch leave return full partial phoenix past
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import lion_road as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()
FLAGS="G470,G472,G486"
INTERACT = ["wait 335", "hold z 105"]


def read_result(case):
    log=(OUT/("lion_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[LION\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",len(rows),*rows[-1])
    return rows,log


def run(case, steps, x=116, z=14.8, start="M250", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="", hour=15, lead="P103", lv="15"):
    import playbot
    name = "lion_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("bank_" + uuid.uuid4().hex + ".bin")
    args = ["liontrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"lionsave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=164)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[LION-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M250", choice="0,0", extras=()):

    import playbot
    payload = (OUT / ("lion_" + seed) / "state.bin").read_bytes()
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, [f"untilmap {mid} 28000", "wait 5610", CHECK, *steps],
                        17, 11, "M903", "G000", save=save, extra=["loadsave " + dest.stem[4:],"tank",*extras], party="", choice=choice)
        assert "LOADSAVE done on " in log and rows[0][0]==mid,(case,mid)
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()


def engine(case):
    down=[CHECK,"face 116 12",*INTERACT,"until G1810 9500","wait 820",CHECK,"shot @name_low"]
    fetch=["goto 120 12.4 6900","face 120 10",*INTERACT,"until G477 8300",
           "wait 910",CHECK,"shot @name_bank","goto 120 12 5300","face 120 10",
           *INTERACT,"wait 1210",CHECK]
    if case=="down": return run(case,down,party="P104",save="G1810",extra=["tank"])
    if case=="fetch": return reload_game("down",case,fetch)
    if case=="leave": return run(case,[CHECK,"face 116 12",*INTERACT,"wait 1130",CHECK],choice="1")
    if case=="return": return reload_game("down",case,[
        "goto 120 19 8100","goto 155 20 18500","hold right 2330","untilmap M251 24600","wait 2200",CHECK,
        "goto 5 20 9100","hold left 2270","untilmap M250 25000","wait 1740",CHECK,
        "goto 120 18 19400",*fetch])
    if case in ("full","partial"): return run(case,[*down,*fetch],extra=["tank","pack "+("99" if case=="full" else "98")])
    if case=="phoenix": return run(case,[*down,*fetch],lead="P104",flags=FLAGS+",G585,G1661",party="P131",extra=["tank"])
    if case=="past": return run(case,[CHECK,"face 116 12",*INTERACT,"wait 1020",CHECK],flags=FLAGS+",G477")
    raise ValueError(case)

def verify(case,rows,log):
    expected="-P104-P131" if case=="phoenix" else "-P103-P104" if case in ("fetch","return","down") else "-P103"
    assert all(row[2]==expected for row in rows),(case,rows)
    start=rows[0]
    end=rows[-1]
    took=case in ("fetch","full","partial","return","phoenix")
    flags="110000" if took else dict(down="100000",past="010000",leave="000000")[case]
    assert end[0]=="M250" and end[1]==flags,(case,rows)
    assert sum(map(int,end[3:5]))==sum(map(int,start[3:5]))+2*int(took),(case,rows)
    if case=="past": assert "Only reeds now" in log and "Climb down." not in log
    if case=="leave": assert "CHOICE 1: Leave it." in log and "[LION-ACTION]" not in log
    if case in ("down","fetch","return","full","partial","phoenix"):
        low=next(r for r in rows if r[1].startswith("10") and r[0]=="M250")
        assert 1.75<float(low[6])<2.1 and 5.2<float(low[7])<6.4,(case,low)
    if case in ("fetch","return"):
        assert "LOADSAVE done on " in log and start[1]=="100000"
    if case=="return":
        assert [r[0] for r in rows[:3]]==["M250","M251","M250"] and all(r[1]=="100000" for r in rows[:3])
    if took:
        assert "[LION-ACTION] reach" in log and "[LION-ACTION] climb" in log
        assert log.count("Got Rice Ball x2.")==1
        assert ("Akodo tacticians do not fall" in log)==(case!="phoenix")
        assert float(rows[-2][6])>2.28 and float(rows[-2][7])>6.8,(case,rows)
        excess=dict(full=2,partial=1).get(case,0)
        assert int(end[4])==excess and ("extra rice went into storage" in log)==bool(excess)
        if excess: assert int(end[3])==99

class LionRoad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_generated(self):
        import gen_maps,stage_quests
        maps={mid:deepcopy(self.maps[mid]) for mid in story.EDITED}
        gv=deepcopy(self.gv)
        for mid,ids in story.EDITED.items():
            _,built=gen_maps.make(mid)
            stage_quests.retain_coast(mid,built.ev,maps[mid])
            for n in ids:
                self.assertEqual(built.ev[f"#{n}#"],maps[mid]["event"][f"#{n}#"])
        for _ in range(2): story.apply(maps,gv)
        self.assertEqual(gv,self.gv)
        self.assertEqual(maps,{mid:self.maps[mid]for mid in story.EDITED})
        with self.assertRaises(ValueError): story.apply(maps,{"G1810":{"name":"occupied"}})
        with self.assertRaises(ValueError): story.retain("M250",{"#100#":{}},maps["M250"])

    def test_ledge(self):
        e=self.maps["M250"]["event"]
        top=e["#6#"]["page"]
        self.assertEqual(top[0]["cmdblock"][1]["cmdblocks"][1],[])
        self.assertEqual(top[1]["reqs"],[story.flag("G477")])
        self.assertNotIn("I100",str(top))
        parcel=e["#100#"]["page"][0]
        self.assertEqual(parcel["reqs"],[story.flag("G1810"),story.flag("G477",False)])
        self.assertEqual(parcel["reqs"],top[2]["reqs"])
        rows=parcel["cmdblock"]
        self.assertEqual([(r.get("itemid"),r.get("num")) for r in rows if r["cmd"]=="cmd_itemop"],[("I100",2)])
        self.assertEqual(rows.count(story.setv("G477")),1)
        self.assertIn('dataid=="P103"',rows[4]["code"])
        self.assertEqual(rows[5]["cmdblocks"][1],[])
        self.assertIn("Akodo tacticians",rows[5]["cmdblocks"][0][0]["text"])
        self.assertIn("roomForRice",rows[6]["code"])
        self.assertNotIn("G1227",str(rows))
        self.assertNotIn("G1244",str(rows))


if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1] in ("--engine","--check"):
        targets=sys.argv[2:]
        if not targets and sys.argv[1]=="--engine":
            raise SystemExit("Pass one or more case names or all")
        for key in (CASES if not targets or targets==["all"] else targets):
            if key not in CASES: raise ValueError(key)
            (engine if sys.argv[1]=="--engine" else read_result)(key)
    else:
        unittest.main()
