"""Original and interrupted Hida coda from the real M452 door to the school."""
from copy import deepcopy
import json
from math import atan2,cos,pi
from pathlib import Path
import re
import sys
import unittest

import playbot
from test_garden_night import OUT,PROJ
import hida_marker as mile

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CASES="truth dry alone guard late old party normal interrupt"
MUSTER="G060=12,G1162,G1170,G1176,G1179,G1181,G1183,G1184,G1185,G1187,G1190,G1191,G1192,G1193,G1194,G1195,G1196,G1197,G1227=179"
TASKS="G1800,G1801,G1215,G1217,G1218,G1220,G1221,G1802,G1803,G1804"

def scenario(k):
    assert k in CASES.split()
    return k not in ("alone","guard"),k not in ("alone","late"),k in ("truth","guard","party","normal")

def engine(k):
    sq,freed,truth=scenario(k)
    flags=[MUSTER]
    if sq:flags.append("G051")
    if freed:flags.append("G1178")
    if truth:flags.append("G285")
    if k!="old":flags.append(TASKS)
    if k=="late":flags.append("G1695")
    party=[f"P{i}" for i in range(101,108)]
    if k=="party":party[-1]="P122"
    tag="mile_"+k
    _,late=playbot._launch(tag,"M452",86,19,
        ["wait 11331","face 88 19","wait 911",TRACE,"hold z 68","until G1199 225000",
         "wait 1231","shot "+tag+"_end","wait 620"],
        vars_=",".join(flags),party=",".join(party),lead="P100",lv="69",
        extra=[tag,"encinc 0","clock 7.1"]+(["hear"] if k=="normal"else[]),
        hidden=True,laptop=True,quiet=True,choice="0",fast=k!="normal",secs=329)
    assert not late
    verify(k)

def verify(k):
    sq,freed,truth=scenario(k)
    tag="mile_"+k
    body=(OUT/tag/"log.txt").read_text(encoding="utf8",errors="replace")
    assert "BOT finished"in body and "ARRIVE M200"in body and "ARRIVE M140"in body
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT STUCK|NOT reached|NOT set|EventRunner ERROR|dressing unavailable|HEAR CUT",body)
    data=re.findall(r"^\[MILE\] (\w+) (M\d+) (\w+) B(\d+) G([01]+) V([01]*) Q([01]) A(\d+) O(\d+) E(\d+)$",body,re.M)
    rows={label:row for label,*row in data}
    assert len(rows)==len(data)
    assert rows["school"][:3]==["M200","P101","253"]
    assert rows["school"][3][3:5]=="11" and rows["school"][5]=="0"
    expected=f"{int(sq)}{int(freed)}110{int(truth)}"
    for name in ("places","walk","marker","thanks","west","answer","wall"):
        row=rows[name]
        assert row[:5]==["M140","P100","254",expected,"11"+str(int(sq))+str(int(sq and freed))],(name,row)
        assert row[-1]=="0"
    assert rows["end"][5:7]==["0","0"],rows["end"]
    assert ("eggs"in rows)==(sq and freed)
    actors={}
    for label,id_,key,x,y,z,h,clip in re.findall(r"^\[MILE-BODY\] (\w+) (\d+) (\w+) (\S+) (\S+) (\S+) (\S+) (\S+)$",body,re.M):
        actors[label,int(id_)]=key,float(x),float(y),float(z),float(h),clip
    rig={(label,int(actor)):list(map(float,(offset,h,l,r))) for label,actor,offset,h,l,r in
         re.findall(r'^\[MILE-RIG\] (\w+) (\d+) (\S+) (\S+) (\S+) (\S+)$',body,re.M)}
    for n,support in ((0,.4),(8,0.)):
        for label in ('walk391',)if k=='interrupt'else ('walk391','walk1174','west674','answer614'):
            offset,h,l,r=rig[label,n]
            assert abs(offset-support)<.0001 and abs(actors[label,n][2]-support-2.0185546875)<.0001
            assert 3.15<h<3.55 and min(l,r)>2.047 and min(l,r)<2.174,(label,n,rig[label,n])
    assert actors["places",0][0]=="trav_natsuko"
    assert actors["places",8][0]==actors["original",8][0]
    for label in ("original","places","walk","walk391"):
        assert actors[label,8][0].startswith("side_kage")
    def line(phrase):
        return sum(phrase in item for item in body.splitlines() if item.startswith("[RT] MSG "))
    once=2 if k=="normal" else 1
    assert line(mile.EGGS)==once*int(sq and freed)
    assert line("You told me the truth about the wedding.")==once*int(truth)
    assert line("I never thanked you properly.")==once*int(not truth)
    for phrase in ("At the first marker","Someday.","Not by dying.","She turns back toward the Wall."):
        assert line(phrase)==once,phrase
    if k=="normal":assert "[RT] HEAR SAY"in body
    def shot(label):
        assert label in rows and body.count("bot_"+tag+"_"+label+".raw")==1,(label,list(rows))
    shot("walk391")
    for n in (0,8):
        assert actors["walk391",n][1]<actors["walk",n][1]-.08
        assert abs(actors["walk391",n][3]-actors["walk",n][3])<.025
    if k=="interrupt":
        assert rows["interrupted"][5:7]==["0","0"] and "walk1174"not in rows
        for n in (0,8,9,10):
            assert actors["original",n][1:4]==actors["interrupted",n][1:4]
    else:
        for label in ("walk1174","west208","west674","answer614"):
            shot(label)
        for n,x,z in ((0,29.11,10.58),(8,28.4,11.55)):
            assert actors["walk1174",n][1]<actors["walk391",n][1]-.4
            assert abs(actors["marker",n][1]-x)<.01 and abs(actors["marker",n][3]-z)<.01
            assert cos(actors["west674",n][4]+pi/2)>.99
        assert cos(actors["west208",8][4]+pi/2)>.99
        assert cos(actors["west208",0][4]+pi/2)<.95
        h=atan2(28.4-29.11,11.55-10.58)
        assert cos(actors["answer614",0][4]-h)>.99 and cos(actors["answer614",8][4]-h)<-.99
        assert cos(actors["wall",0][4])>.99
        if sq and freed:
            for label in ("eggs393","eggs1292"):shot(label)
            for n,x in ((9,30.65),(10,30.19)):
                assert actors["eggs1292",n][1]<actors["eggs393",n][1]-.55
                assert abs(actors["still",n][1]-x)<.01
        elif sq:
            assert actors["original",9][1:4]==actors["wall",9][1:4]
        for n in (8,9,10):
            if ("original",n)in actors:assert actors["original",n][1:4]==actors["end",n][1:4]
    print(tag,rows["end"],rows["school"],flush=True)

class FirstMile(unittest.TestCase):
    def test_road(self):
        room=json.loads((PROJ/"data/map.json").read_bytes())["M140"]
        source=mile.original(room)
        story=mile.rows(source)
        self.assertEqual([story[i]["time"] for i in (6,8,11)],[320,460,760])
        self.assertIn("lord.dir = -Math.PI * 0.5",story[5]["code"])
        self.assertIn("scout.dir = -Math.PI * 0.5",story[7]["code"])
        self.assertIn("::aimdir",story[10]["code"])
        self.assertEqual([a["lvar"]for a in story[14]["reqs"]],["G051","G1178"])
        self.assertEqual(story[20]["dest"]["mapid"],"M200")
        staged=deepcopy(source)
        for _ in range(2):
            mile.stage({"M140":staged})
            self.assertEqual(staged,room)

if __name__=="__main__":
    if "--engine"in sys.argv:
        for name in sys.argv[2:]:engine(name)
    else:unittest.main()
