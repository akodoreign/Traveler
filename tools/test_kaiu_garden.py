"""M560 artists. Check the real voices, paper demonstration, landing and old save.

--engine all runs legacy, visit, north, then home in order.
"""
from itertools import combinations
import json
import math
from pathlib import Path
import re
import sys
import tempfile
import unittest
import uuid

from test_jade_tanto import OUT,PROJECT
from test_kaiu_mami import CRANE
from test_kaiu_yutaka import YARD
from kaiu_garden import ROOT,build

CASES=("legacy","visit","north","home")
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BLUE=["goto 54 24 8600","face 54 26","wait 380","hold z 120","wait 5620",CHECK]
RED=["goto 60 21 10500","face 60 23","wait 410","hold z 120","wait 10970",CHECK]
BACK=["goto 60 25 13600","face 60 23","wait 390","hold z 110","wait 11450",CHECK]


def plan(case):
    # Arrive where M513 #16 puts the player. Keep clear of the central
    # standards, leave via the original keep route and walk back in.
    if case=="home":
        return [*RED,*BLUE,"goto 58 18 8500","goto 74 18 8900","goto 74 2 14200",
            "untilmap M510 24000","wait 1740","goto 74 68 9600","goto 74 78 11000",
            "untilmap M560 24000","wait 1690","goto 74 24 11000","wait 970",CHECK,"shot @name_return"]
    if case=="north": return ["goto 58 30 13900",*BACK,*BLUE]
    if case=="visit": return [*RED,*BLUE,*RED]
    return []


def run(case):
    import playbot
    name="paper_"+case
    here=Path(playbot.TOOL)
    legacy=case=="legacy"
    loading=case=="visit"
    target=Path("tmp")/("paper_"+uuid.uuid4().hex+".bin")
    out=here/target
    args=["hear","gardenproof "+name]
    if legacy: args+=["gardenlegacy "+target.as_posix()]
    flags="G489,G1227=358"
    if case in ("legacy","visit"): flags+=",G293=7,G294=2"
    if case=="home": flags="G489,G491,G498,G499,G509,G510,G1227=222"
    if case=="north": flags="G489,G491,G498,G1227=49"
    mid,x,z="M560",74,24
    if case=="north": x,z=74,34
    party="P132" if case!="north" else ""
    steps=["wait 3020",CHECK,"shot @name_start",*plan(case),"wait 640"]
    dest=None
    try:
        if loading:
            blob=(OUT/"paper_legacy"/"state.bin").read_bytes()
            assert len(blob)>1024
            folder=here/"savedata"
            folder.mkdir(exist_ok=True)
            dest=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
            with dest.open("xb") as f: f.write(blob)
            args+=["loadsave "+dest.stem[4:],"tank"]
            mid,x,z,party,flags="M903",17,11,"","G000"
            steps=["untilmap M560 31000","wait 4510",*steps]
        _,late=playbot._launch(name,mid,x,z,[a.replace("@name",name) for a in steps],lead="P103",
                              vars_=flags,party=party,lv="30",quiet=True,hidden=True,
                              fast=False,extra=args,secs=238)
        assert not late
        verify(case)
        if legacy: (OUT/name/"state.bin").write_bytes(out.read_bytes())
    finally:
        if dest and dest.exists() and dest.read_bytes()==blob: dest.unlink()
        if out.exists(): out.unlink()


def verify(case):
    folder=OUT/("paper_"+case)
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not any(t in log for t in (
        "NOT set","NOT reached","BOT threw ","AN ERROR"," threw ","Exception in thread","BOT STUCK",
        "runtime error","HEAR CUT ","[RT] voice:")),case
    if case=="visit":
        assert "LOADSAVE done on " in log and "LOADSHOT at M560" in log
    if case=="legacy": assert "[KAIU-LEGACY]" in log
    if case=="home": assert "BOT reached M510 " in log and "BOT reached M560 " in log
    keys=[] if case=="legacy" else [CRANE,YARD]+([CRANE] if case=="visit" else [])
    for kind in ("SAY","END"):
        heard=[int(k) for k in re.findall(r"HEAR "+kind+r" (-?\d+)",log)]
        assert [k for k in heard if k in (YARD,CRANE)]==keys,(case,kind,heard)
    rows=re.findall(r"\[KAIU\] (.*)",log)
    party=re.findall(r"\[KAIU-TEAM\] (.*)",log)
    idle=re.findall(r"\[KAIU-IDLE\] (.*)",log)
    assert len(rows)==len(keys)+1+int(case=="home"),rows
    assert idle==["0 0"]*len(rows),idle
    guards={"legacy":"7 2 0 0 0 358","visit":"7 2 0 0 0 358","north":"0 0 1 0 0 49","home":"0 0 1 1 1 222"}
    for row in rows:
        assert row.endswith(guards[case]),row
        if case=="home" and row==rows[-1]:
            assert abs(float(row.split()[0])-37.)<.65 and abs(float(row.split()[2])-12.)<.65,row
        for expected in ["8:27.0,2.0,13.0","9:30.0,2.0,11.5","5:32.0,2.0,13.0"]:
            assert expected in row,row
        if row==rows[0]:
            assert ('"10:' in row)==(case in ("visit","legacy")),row
            assert ('"11:' in row)==(case=="north"),row
    team={"north":"-P103 0","home":"-P103-P132 0"}.get(case,"-P103-P132 1")
    assert party==[team]*len(rows),party
    shots=[s.split() for s in re.findall(r"\[KAIU-SHOT\] (.*)",log)]
    labels=[n for k in keys for n in (("wall",) if k==YARD else ("raise","castle","charge","fire","ash"))]
    assert [r[2] for r in shots]==labels,(case,shots)
    visitors=[r.split() for r in re.findall(r"\[KAIU-GROUP\] (.*)",log)]
    for row in shots:
        page=row[2]
        assert (folder/("paper_"+case+"_"+page+".png")).is_file()
        x,y,z,u,v,w=map(float,row[4:10])
        assert math.dist((x,z),(u,w))>1.15 and y==2. and abs(v-2.4)<.01,row
        assert row[10:13]==(["0","0","1"] if page=="wall" else ["1","1","0"]),row
        if page=="fire": assert int(row[13])>=4,row
        if page in ("raise","castle","wall"): assert row[13]=="0",row
        assert int(row[14])=={"home":1,"north":0}.get(case,2),row
        places=[(x,z),(u,w)]
        for j in range(int(row[14])):
            i,bx,by,bz=visitors.pop(0)
            assert int(i)==j and abs(float(by)-2.4)<.01
            places.append((float(bx),float(bz)))
        assert all(math.dist(a,b)>.85 for a,b in combinations(places,2)),places
    assert not visitors,visitors
    print(case,"PASS",len(rows),"visits",len(shots),"shots",team)


class Garden(unittest.TestCase):
    def test_pair(self):
        import gen_maps
        d=json.loads((PROJECT/"data/map.json").read_bytes())
        yard=d["M560"]["event"]
        _,ev=gen_maps.make("M560")
        for source in (ev.ev,yard):
            for n,(id_,coords) in enumerate([("EP570",[54,4,26,2]),("EP571",[60,4,23,2])],8):
                a=source[f"#{n}#"]
                self.assertEqual((a["mdlid"],a["pos"],a["role"],a["moveaction"]),(id_,coords,"villager","stop"))
                self.assertEqual(a["msg"],yard[f"#{n}#"]["msg"])
                for no,other in source.items():
                    if a==other or other.get("moveaction")=="rt_follow": continue
                    self.assertGreaterEqual(math.dist(coords[:3],other["pos"][:3]),4.)
                self.assertGreater(math.dist([74,4,24],coords[:3]),12.)
        for n in (10,11): self.assertEqual(yard[f"#{n}#"]["pos"],[78,4,28,2])

    def test_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            env=root/"native_environment"
            env.mkdir()
            (root/"native_chara").mkdir()
            (root/"native_chara/town.mot").write_bytes((ROOT/"native_chara/town.mot").read_bytes())
            (env/"tex").mkdir()
            for tex in ("cm_white.png","court_wall.png"):
                original=ROOT/"native_environment/tex"/tex
                self.assertTrue(original.is_file())
                (env/"tex"/tex).touch()
            build(root)
            files=[f for f in env.iterdir() if f.is_file()]
            self.assertEqual(len(files),11)
            for f in files:
                self.assertEqual(f.read_bytes(),(ROOT/"native_environment"/f.name).read_bytes(),f.name)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--check"]):
        for n in CASES if sys.argv[2:]==["all"] else sys.argv[2:]:
            (run if sys.argv[1]=="--engine" else verify)(n)
    else: unittest.main()
