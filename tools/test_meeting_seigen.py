"""Escort the Keeper of the House Honor past Seigen on the west road."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE="G060=3,G300,G301,G332,G1227=15"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def route(k):
    def fresh(cmd,flags="",mid="M201",x=30,z=19,party=""):
        return (mid,x,z),cmd,"",True,8.5,party,flags,[]
    def load(seed,steps,mid="M201"):
        return (mid,"escort_"+seed),steps,"",True,None,"","",[]
    start=["warp M201 30 19","untilmap M201 41000","wait 2720",TRACE]
    move=lambda x,z=19:[f"goto {x} {z} 12980","wait 2133",TRACE]
    to=move(53)
    finish=move(68)
    if k=="begin":return fresh(start,"","M903",17,11)
    if k=="gate":
        return fresh(["hold right 3400","untilmap M201 41000","wait 4600",TRACE],
                     "","M200",85,19)
    if k=="first":return load("begin",to)
    if k=="retired":return load("first",finish)
    if k=="mountains":return load("retired",move(92))
    if k=="pass":
        return load("mountains",["warp M201 158 28",*move(165,28),"face 170 28","hold right 1220",
                                  "untilmap M202 41100","wait 5950",TRACE])
    if k in ("south","north"):
        z=17.6 if k=="south" else 20.8
        return fresh([*move(53,z),*move(68,z)],"G333,G1637=1","M201",40,z)
    if k in ("old","tracked","rear"):
        flags={"old":"G333","tracked":"G333,G1637=1,G1244=8","rear":"G333,G1637=1"}[k]
        return fresh(["warp M201 39 19","untilmap M201 39000","wait 1210",TRACE,*to,*finish],
                      flags,"M903",17,11,"P101" if k=="rear" else "")
    if k in ("early","rides"):
        return load("begin" if k=="early" else "first",["warp M201 8 28","wait 890",
                 "hold left 1000","untilmap M200 41500","wait 2990",TRACE])
    if k in ("resume","ridesback"):
        return load("early" if k=="resume" else "rides",["hold right 1140",
                     "untilmap M201 38500","wait 3410",TRACE,"warp M201 39 19","wait 1220",TRACE,
                     *to,*finish],"M200")
    if k in ("away","accord","spent","late","finished","locked"):
        flags={"away":"G333","accord":"G333,G302,G232=6","spent":"G333,G302,G232=0",
               "late":"G321,G303,G346,G1207","finished":"G302","locked":"G301=0"}[k]
        return fresh([*to,*finish],flags)
    raise ValueError(k)


def engine(k):
    name="escort_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("escort_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/seed/"state.bin").read_bytes()
        assert len(data)>1024
        mid,x,z,v,party="M903",17,11,"G000",""
        steps[:0]=["untilmap "+dest+" 35000","wait 8500"]
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        with slot.open("xb") as f:f.write(data)
    else:
        mid,x,z=start
        args.append("clock "+str(hour))
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name) for s in steps]+["wait 850"],
                 vars_=v,choice=",".join(answers),lead="P104" if k in ("away","rear") else "P101",lv="1" if k=="birth" else "42",party=party,
                 hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=401)
        assert not late
        if save:
            p=Path(playbot.TOOL)/path
            b=p.read_bytes()
            assert len(b)>1024
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==data
            slot.unlink()
    if save:(OUT/name/"state.bin").write_bytes(b)
    verify(k)
class EscortCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ev=json.loads((PROJ/"data/map.json").read_bytes())["M201"]["event"]

    def test_bands(self):
        import itertools
        import road_companion as a
        for n in [86,87]:
            c=self.ev[f"#{n}#"]
            self.assertEqual(c['pos'],a.MARKS[n])
            # The road runs the length of the 56-block map, including the far verge.
            self.assertGreater(c["mdl"]["r"][5],max(c["pos"][2],56-c["pos"][2])*.5)
            self.assertEqual(c["page"][0]["trigger"],5)
        self.assertEqual(self.ev["#5#"]["moveaction"],"rt_follow")
        for bits in itertools.product((0,1),repeat=9):
            values=dict(zip("G301 G333 G302 G303 G321 G335 G346 G1207 G1321".split(),bits))
            for s in (0,1,2):
                values["G1637"]=s
                active=[]
                for n in [3,86,87]:
                    p=self.ev[f"#{n}#"]["page"][-1]
                    if all((values[r["lvar"]]==r["rvar"] if r["op"]=="==" else values[r["lvar"]]<=r["rvar"])
                           for r in p["reqs"]):active.append(n)
                expected=3 if not bits[1] else 86 if s<2 else 87
                self.assertEqual(active,[expected]if bits[0] and bits[-1] and not any(bits[2:-1])else [])

    def test_support(self):
        import road_companion as a
        b=self.ev["#87#"]["page"][0]["cmdblock"]
        i=b.index(a.setv("G302"))
        self.assertEqual(b[i+1:i+3],[a.setv("G232",5),a.setv(a.STAGE,0)])
        self.assertIn("Kitsuki Seigen will answer",b[i+3]["text"])
        self.assertEqual(b[i+4].get("rtfx"),"df326e4dd3a6")
        self.assertIn("Follow the road away from the Academy.",b[i+5]["text"])
        self.assertEqual(b[i+6]["rvar"],16)
        c=self.ev["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual([r.get("rtfx") for r in c if r.get("rtfx")],["b1d17281f289"]*2)

    def test_repeat(self):
        import road_companion as a
        from copy import deepcopy
        ms={"M201":{"event":deepcopy(self.ev)}}
        v={}
        a.stage(ms,v)
        a.stage(ms,v)
        self.assertEqual(self.ev,ms["M201"]["event"])
        self.assertEqual(v[a.STAGE],a.DESC)
        ms["M201"]["event"]["#87#"]["pos"][0]+=1
        with self.assertRaises(ValueError):a.stage(ms,v)
        with self.assertRaises(ValueError):a.stage({},{a.STAGE:{"name":"busy"}})


def verify(k):
    s=(OUT/("escort_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[RIDE\] (.+)$",s,re.M)
    shots=re.findall(r"^\[RIDE-CAM\] (\w+) ",s,re.M)
    print(k,*rows,shots,sep="\n",flush=True)
    assert rows and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" E0 "in r and " A0 "in r for r in rows)
    intro=k in ("begin","gate")
    rider=k in ("first","resume","old","south","north","rear","tracked")
    join=k in ("resume","ridesback","retired","old","south","north","rear","tracked")
    assert s.count("A plain palanquin on a mountain road.")==s.count("You just did.")==int(intro)
    assert s.count("A man rides up alongside on a tired horse")==s.count("Terrified men notice things.")==int(rider)
    assert s.count("Dragon, sir?")==s.count("Then you will learn something")==int(join)
    assert s.count("Kitsuki Seigen will answer your call in battle")==s.count("A Quiet Word, as often")==int(join)
    assert s.count("Follow the road away from the Academy.")==int(join)
    assert all((" C0 " if k=="late" else " C2 ") in r for r in rows if r.startswith("M201 ") and " G" in r)
    if intro:assert {"stiff901","keeper370"}<=set(shots) and " F201 24.500 9.500" in rows[-1]
    if rider:assert {"approach660","reader435"}<=set(shots)
    if join:
        assert {"dragon634","whisper619"}<=set(shots)
        assert " V0 G1110 H5 "in rows[-1] and " O16 "in rows[-1] and " R0 "in rows[-1]
    if k=="first":assert " V2 G1100 H0 "in rows[-1] and " F201 32.000 9.500" in rows[-1]
    if k in ("early","rides"):assert "M200 " in rows[-1] and " F201 "in rows[-1]
    if k=="mountains":assert s.count("Four days of road.")==1 and " V0 G1111 H5 "in rows[-1]
    if k=="pass":assert "ARRIVE M202 " in s
    if k in ("gate","resume","ridesback"):
        assert "ARRIVE M201 " in s
        assert " M201 " in rows[-1] or rows[-1].startswith("M201 ")
        if k!="gate":
            # Startup echoes the whole command line before the save loads.
            reached=re.search(r"^\[RT\] ARRIVE M201 ",s,re.M)
            moved=re.search(r"^\[RT\] BOT step \d+: warp,M201,39,19",s,re.M)
            assert reached and moved and reached.start()<moved.start()
    if k=="tracked":assert " F101 18.000 12.000" in rows[-1]
    if k=="accord":assert " H6 "in rows[-1]
    if k=="spent":assert " H0 "in rows[-1]


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
