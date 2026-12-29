"""Check each of the five clan keeps offline, then --engine M504 M509 ... or --check all."""
from pathlib import Path
import json
import math
import re
import sys
import unittest
import uuid

from test_jade_tanto import OUT,PROJECT

HALLS={f"M{first+level}":lead for first,lead in
       [(501,"P100"),(506,"P101"),(511,"P103"),(516,"P104"),(526,"P102")] for level in range(4)}
SPECIAL={
    "M504":{11:("EP300",52,55),12:("EP302",47,53)},
    "M509":{11:("EP305",52,54)},
    "M511":{12:("EP313",52,54),13:("EP313",52,54)},
    "M519":{11:("EP586",52,54),12:("EP564",43,54),13:("EP564",47,54),
            14:("EP564",58,54),15:("EP564",61,54)},
    "M529":{11:("EP598",52,54)}
}
PROBE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def cast(mid):
    return {8:("EP646",56,54),**SPECIAL.get(mid,{})}


class KeepDecks(unittest.TestCase):
    def test_generated_cast_and_collision(self):
        import gen_maps
        maps=json.loads((PROJECT/"data/map.json").read_bytes())
        self.assertEqual(gen_maps.KEEP_DAIS,set(HALLS))
        for mid in HALLS:
            m,ev=gen_maps.make(mid)
            with self.subTest(mid=mid):
                start=52 if mid=="M504" else 53
                for z in range(start,57):
                    fills=[v for v in m.objs if v["t"]=="fill" and v["y"]==10 and v["x"]==42
                           and v["w"]==20 and v["z"]<=z<v["z"]+v["d"]]
                    self.assertTrue(fills)
                    self.assertEqual(fills[-1]["blk"],gen_maps.PLANK)
                for events in (maps[mid]["event"],ev.ev):
                    for n,(model,x,z) in cast(mid).items():
                        e=events[f"#{n}#"]
                        self.assertEqual(e["mdlid"],model)
                        self.assertEqual(e["pos"],[x,11,z,2])
                        self.assertTrue(42<x<62 and start<z<57)
                        self.assertIn(e.get("moveaction"),(None,"stop"))


def verify(mid,load):
    name="keep_"+mid+("_load" if load else "")
    log=(OUT/name/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not any(t in log for t in
        ("NOT set","NOT reached","BOT threw ","AN ERROR","threw ","Exception in thread","BOT STUCK","runtime error")),mid
    rows=re.findall(r"\[KEEP\] (.*)",log)
    facing={}
    for row in re.findall(r"\[KEEP-FACING\] (.*)",log):
        k,n,direction=row.split()
        facing[int(k),int(n)] = math.cos(float(direction))
    pts={}
    for row in re.findall(r"\[KEEP-POINT\] (.*)",log):
        k,n,x,y,z=row.split()
        pts.setdefault(int(k),{})[int(n)]=[float(x),float(y),float(z)]
    assert len(rows)==(1 if load else 4),rows
    for i,row in enumerate(rows,1):
        k,where,count,on,off=row.split()
        assert int(k)==i and where==mid and int(count)==(100 if mid=="M504" else 80),row
        assert abs(float(on)-5.9)<.02 and abs(float(off)-5.4)<.02,row
        assert abs(pts[i][0][1]-(5.9 if i in (2,3) else 5.4))<.03,pts[i]
        for n,(_,x,z) in cast(mid).items():
            if mid=="M511" and n==13: continue
            assert pts[i].get(n)==[x*.5,5.5,z*.5],(mid,i,n,pts[i])
            if mid in ("M509","M519","M529") and n!=8:
                assert facing[i,n]<-.99, (mid,i,n,facing)
    if load:
        assert "LOADSAVE done on " in log and "LOADSHOT at "+mid in log
    else:
        assert abs(pts[3][-1][1]-5.9)<.05,pts[3]
        if mid in SPECIAL:
            saved={int(n) for n in re.findall(r"\[KEEP-PREV\] (\d+)",log)}
            assert saved==set(cast(mid))-({"M504":{11},"M511":{13}}.get(mid,set())),saved
    print(name,"PASS",flush=True)


def run(mid,load):
    import playbot
    name="keep_"+mid+("_load" if load else "")
    target=Path("tmp")/("keep_"+uuid.uuid4().hex+".bin")
    src=Path(playbot.TOOL)/target
    args=[]
    steps=["wait 2410",PROBE]
    dest=None
    try:
        if load:
            b=(OUT/("keep_"+mid)/"state.bin").read_bytes()
            folder=Path(playbot.TOOL)/"savedata"
            dest=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
            with dest.open("xb") as f: f.write(b)
            args+=["loadsave "+dest.stem[4:],"tank"]
            steps=["untilmap "+mid+" 26800","wait 4470",*steps,"shot "+name+"_loaded"]
        else:
            if mid in SPECIAL:
                args+=["keepold "+target.as_posix()]
                steps+=["shot "+name+"_cast"]
            steps+=["goto 45 54.6 9400","wait 780",PROBE,"goto 45 56 7400","goto 49 56 9100",
                    "wait 960",PROBE,"goto 49 49.7 11000","wait 940",PROBE]
        xy=(17,11) if load else (45,49)
        # Freeze the M509 audience before dismissal. G430 alone auto-plays
        # the entire meeting and sets G432 before the first bot command.
        _,late=playbot._launch(name,"M903" if load else mid,*xy,steps+["wait 580"],lead=HALLS[mid],
                               party="" if load else ("P131" if HALLS[mid]=="P104" else "P132"),lv="30",quiet=True,hidden=True,fast=True,
                               vars_="G430,G439" if mid=="M509" and not load else "G000",extra=args,secs=140)
        assert not late,name
        verify(mid,load)
        if not load and mid in SPECIAL: (OUT/name/"state.bin").write_bytes(src.read_bytes())
    finally:
        if dest and dest.exists() and dest.read_bytes()==b: dest.unlink()
        if src.exists(): src.unlink()


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--check"]):
        for mid in HALLS if sys.argv[2:]==["all"] else sys.argv[2:]:
            for load in ([False,True] if mid in SPECIAL else [False]):
                (run if sys.argv[1]=="--engine" else verify)(mid,load)
    else: unittest.main()
