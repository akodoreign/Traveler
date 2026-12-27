"""M511 raised tatami. Native cases in order: legacy, load, first, later, top."""
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

from test_jade_tanto import OUT,PROJECT,NOTE

CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CASES=("legacy","load","first","later","top")
STEP=["goto 45 54.6 9600","wait 910",CHECK,
      "goto 48 54.6 8300","wait 1030",CHECK,"shot @name_high",
      "goto 47 50.7 9100","wait 780",CHECK,
      "goto 49.6 51.8 7900","wait 970",CHECK,"shot @name_look"]
STILL={8:("EP646",56),12:("EP313",52),13:("EP313",52),103:("EP578",50)}


def run(case):
    import playbot
    name="dais_"+case
    load=case in ("load","top")
    old=case=="legacy"
    watch=old or load or case=="before"
    flags="G489,G1875,G1883,G492=3"
    if watch: flags+=",G1788=5,G1227=375"
    if case=="later": flags+=",G491,G494=1,G499,G1227=49"
    target=Path("tmp")/(name+uuid.uuid4().hex+".bin")
    src=Path(playbot.TOOL)/target
    args=[f"daisprobe {case} {target.as_posix()}"]
    steps=["wait 2560",CHECK,"shot @name_base"]
    if case=="top":
        steps+=[*NOTE[1:],CHECK,"goto 45 49 7700","wait 640",CHECK]
    elif not old:
        steps+=STEP
        if watch: steps+=[*NOTE,CHECK]
        else:
            steps+=["goto 52 51.8 9100","face 52 54","wait 320","hold z 117","wait 2030",
                    "goto 56 51.8 9100","face 56 54","wait 320","hold z 117","wait 2040",CHECK,"shot @name_east"]
    dest=None
    try:
        if load:
            b=(OUT/"dais_legacy"/("top.bin" if case=="top" else "state.bin")).read_bytes()
            folder=Path(playbot.TOOL)/"savedata"
            dest=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
            with dest.open("xb") as f: f.write(b)
            args+=["loadsave "+dest.stem[4:],"tank"]
            steps=["untilmap M511 26800","wait 4470",*steps]
        game="M903" if load else "M511"
        xy=(17,11) if load else (45,49)
        _,late=playbot._launch(name,game,*xy,[s.replace("@name",name) for s in steps]+["wait 620"],
                               choice="1",lead="P103",party="" if load else "P132",
                               vars_="G000" if load else flags,lv="30",quiet=True,hidden=True,
                               fast=True,extra=args,secs=165)
        assert not late,case
        if old:
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
            (OUT/name/"top.bin").write_bytes(src.with_suffix(".bin.top").read_bytes())
    finally:
        if dest and dest.exists() and dest.read_bytes()==b: dest.unlink()
        if old:
            for path in (src,src.with_suffix(".bin.top")):
                if path.exists(): path.unlink()
    verify(case)


def verify(case):
    log=(OUT/("dais_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[DAIS\] (.*)",log)]
    points={}
    for n,i,x,y,z in re.findall(r"\[DAIS-POINT\] (\d+) (-?\d+) (\S+) (\S+) (\S+)",log):
        points.setdefault(int(n),{})[int(i)]=[float(x),float(y),float(z)]
    print(case,rows[-1] if rows else [],points.get(3,{}).get(0))
    assert "BOT finished" in log and rows and not any(t in log for t in
        ("NOT set","NOT reached","BOT threw ","AN ERROR","threw ","Exception in thread","BOT STUCK","runtime error")),case
    if case=="before": return
    for row in rows:
        n=int(row[0])
        assert row[5]=="80" and abs(float(row[6])-5.9)<.02 and abs(float(row[7])-5.4)<.02,row
        for i,(_,x) in STILL.items():
            on=(i==8 or (i==12 and row[2]=="0") or (i==13 and row[2]=="1") or (i==103 and row[3]=="5"))
            if on: assert points[n][i]==[x*.5,5.5,27.],points[n]
            else: assert i not in points[n],points[n]
        for i in (11,14,15):
            # The ceremony camera can cull the farther hall actors.
            if i in points[n] or (n==1 and case!="top"): assert points[n][i][1]==5.,points[n]
    if case=="legacy":
        print(case,"PASS")
        return
    if case in ("load","top"):
        assert "LOADSAVE done on " in log and "LOADSHOT at M511" in log
        poses=re.findall(r"\[DAIS-STANCE\] (.*)",log)
        assert len(poses)==2
        for pose in poses:
            x,y,z,u,v,w=map(float,pose.split())
            assert abs(y-5.4)<.03 and abs(v-5.4)<.03 and (x-u)**2+(z-w)**2>.95,pose
    if case=="top":
        assert len(rows)==3 and rows[1][1:5]==["1","0","0","359"],rows
        assert abs(points[1][0][1]-5.9)<.03,points[1]
        assert abs(points[2][0][1]-5.4)<.03 and abs(points[3][0][1]-5.4)<.03,points[2]
        assert "[DAIS-WATCH] listen" in log and "[DAIS-WATCH] write" in log
        print(case,"PASS")
        return
    assert len(rows)==6
    for n in (1,2,3,4,5,6):
        y=points[n][0][1]
        assert abs(y-(5.9 if n in (2,3) else 5.4))<.032,points[n]
    assert abs(points[3][-1][1]-5.9)<.05,points[3]
    if case=="load":
        assert rows[-1][1:5]==["1","0","0","359"]
        assert "[DAIS-WATCH] listen" in log and "[DAIS-WATCH] write" in log
    else:
        assert "Every floor has a stair back down." in log
        if case=="later": assert "Akodo Shizue." in log and rows[-1][2]=="1"
        if case=="first": assert "MSG : ..." in log and rows[-1][2]=="0"
        assert abs(points[6][-1][1]-5.4)<.03,points[6]
    print(case,"PASS")


class Dais(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hall=json.loads((PROJECT/"data/map.json").read_bytes())["M511"]

    def test_authored_and_generated(self):
        import gen_maps,stage_quests
        m,ev=gen_maps.make("M511")
        stage_quests.retain_coast("M511",ev.ev,self.hall)
        self.assertIn(dict(t="fill",x=42,y=10,z=53,w=20,h=1,d=4,blk=gen_maps.PLANK),m.objs)
        for e in (self.hall["event"],ev.ev):
            for n,(actor,x) in STILL.items():
                r=e[f"#{n}#"]
                self.assertEqual((r["mdlid"],r["pos"]),(actor,[x,11,54,2]))
            self.assertEqual(e["#102#"]["pos"],[48,10,44,2])
            self.assertEqual(e["#11#"]["pos"],[52,10,34,2])


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--check"]):
        for case in CASES if sys.argv[2:]==["all"] else sys.argv[2:]:
            (run if sys.argv[1]=="--engine" else verify)(case)
    else: unittest.main()
