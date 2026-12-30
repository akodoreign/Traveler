"""Read the last party after the real six-slot exchange, including exhausted choices."""
from pathlib import Path
from hashlib import sha256
import json
import re
import sys
import unittest

import playbot
from test_pearl_road import CAMP,FULL,check,OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CASES="all old swapped firstcancel backout six sixcancel mixed stop prior replay"
IDLE={"prior","replay"}
PARENT={"mixed":"mixed"}
JOIN={"all","stop"}
TAPS={"swapped":[1,0,3,0],"firstcancel":[1,4,0],"backout":[1,2,4,0],
      "six":[1,0,0]*6,"sixcancel":[1,4]*6,"mixed":[1,0,0,0]}
FRAMES="dimming315 dimming979 dimming1754 glade422 glade1507 unmask365 unmask794 unmask1346 unmask2045 cry544 cry1511"

def last(k):
    ids=[100+i for i in range(8)]
    if k in JOIN:return 0,0,ids,1
    mask=30 if k=="swapped"else 15
    party=[i for i in ids if not mask&(1<<(i-100))]
    r=iter(TAPS.get(k,[0]))
    for _ in range(6):
        if next(r)==0:break
        a=next(r)
        if a==4:continue
        b=next(r)
        if b==4:continue
        party[a]=[i for i in ids if i not in party][b]
    else:return mask,sum(1<<(i-100)for i in ids if i not in party),party,0
    return mask,sum(1<<(i-100)for i in ids if i not in party),party,1

def engine(k,callback=None):
    assert k in CASES.split()
    name="orbit_"+(callback[0] if callback else k)
    flags=CAMP+",G1178,G1179,G1180,G1181,G1183,G1184,G1187,G1190,G1191,G1227=179,G1189=8"
    args=[name,"clock 13.0","encinc 0"]
    lead,party,loc="P100",FULL,("M453",46,13)
    slot=None
    if k not in JOIN and k not in IDLE:
        flags=flags.replace("G1801,","")+",G1160="+("225"if k=="swapped"else"240")
        party="P101,P102,P103"
        if k=="swapped":lead="P104"
    if k in IDLE:flags+=",G1195,G1192,G1193"
    if k=="replay":flags+=",G1194,G1196,G1197"
    if k in PARENT:
        from test_eight_shields import verify as prior
        prior(PARENT[k])
        raw=(OUT/("jade_"+PARENT[k])/"state.bin").read_bytes()
        assert len(raw)>1024
        print("Loading",k,PARENT[k],sha256(raw).hexdigest(),flush=True)
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(p for n in range(90,97)if not(p:=folder/f"save{n:03d}.bin").exists())
        args=[name,"encinc 0","loadsave "+slot.stem[4:7]]
        flags="G000"
        party=""
        loc=("M903",17,11)
    if k=="old":args+=["hear"]
    steps=[TRACE]
    if callback:
        assert k not in PARENT and k not in IDLE
        flags+=callback[1]
        steps.append(callback[2])
    if k in IDLE:steps+=["untilmap M453 53006","wait 6812"]
    else:steps+=["until G1197 949500","wait 543"]
    steps+=[TRACE,"shot "+name+"_end","wait 736"]
    if callback:
        # The callback also records the state just before Crane takes the stage.
        steps.append(callback[2])
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        answer=",".join(map(str,TAPS.get(k,[0])+[1]))
        _,late=playbot._launch(name,*loc,steps,vars_=flags,lead=lead,party=party,lv="69",
            hidden=True,laptop=True,quiet=True,fast=k!="old",choice=answer,extra=args,secs=1020)
        assert not late
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k,callback[0]if callback else None)

def verify(k,tag=None):
    case=tag or k
    s=check("orbit_"+case)
    def dialogue(phrase):
        printed=sum(phrase in line for line in s.splitlines() if line.startswith("[RT] MSG "))
        if k!="old":return printed
        keys=re.findall(r"^\[RT\] HEAR SAY (-?\d+) .*?"+re.escape(phrase),s,re.M)
        assert printed==2*len(keys),(phrase,printed,keys)
        for key in set(keys):assert s.count("[RT] HEAR END "+key+" ")==keys.count(key),key
        return len(keys)
    if k=="old":assert "[RT] HEAR "in s and "-rtfast"not in s
    if k in PARENT:assert "LOADSAVE done"in s
    rows=dict(re.findall(r"^\[ORBIT\] (\w+) (.+)$",s,re.M))
    print(k,*rows.values(),sep="\n",flush=True)
    assert "The debate:"not in s and "One of her eight shields breaks"not in s
    clear=" A0 W0 P0 L0 D0 R0 U0 E0"
    assert rows["final"].endswith(clear)
    if k in IDLE:
        assert len(rows)==1 and "wings of smoke"not in s and "glade dissolves"not in s
        return
    original,mask,active,confirmed=last(k)
    h=4 if k=="mixed"else 8
    assert s.count("VICTORY!")>=3
    assert s.index("Body of Damned Time")<s.index("stars go out one by one")<s.index("empty, and glow blue")<s.index("EMPRESS!")<s.index("At the last she breaks")
    assert re.search(r"\[RT\] order now: .*The Empress of Nothing",s)
    for phrase in ("stars go out one by one","empty, and glow blue","I was going to be EMPRESS!"):
        assert dialogue(phrase)==1,phrase
    assert rows["menu"].startswith(f"M453 G111000 B{original} H{h} ")
    key="".join(f"P{x}"for x in active)
    assert rows["release"].startswith(f"M453 G1110{confirmed}0 B{mask} H{h} {key} ")
    assert rows["combat"].startswith(f"M806 G1110{confirmed}0 B{mask} H{h} {key} ")
    assert rows["final"].startswith(f"M453 G1111{confirmed}1 B{mask} H{h} {key} ")
    assert s.index("At the last she breaks")<s.index("Starving.")<s.index("[RT] CHOICE 1: Don't save.")<s.index("[ORBIT] final")
    for tag in ("menu","release","combat"):assert rows[tag].endswith(clear)
    if k=="stop":assert rows["interrupt"].endswith(clear)
    lights=[]
    for tag in FRAMES.split():
        row=rows[tag]
        assert row.startswith("M453 G1110") and row.endswith(" U1 E0")
        party,cast=row.split()[4:6]
        assert s.count("bot_orbit_"+case+"_"+tag+".raw")==1
        if tag.startswith("dimming"):
            assert " A0 W0 "in row
            lights.append(int(re.search(r" L(\d+)",row)[1]))
        elif tag.startswith("glade"):
            assert sorted(re.findall(r"P\d+",cast))==[f"P10{i}"for i in range(8)]
            assert " A9 W0 P1 L0 D0 R0 "in row
        elif tag.startswith("unmask"):
            count=0 if tag=="unmask365"else 1 if tag=="unmask794"else 2
            assert f" A1 W0 P1 L0 D{count} R{count} "in row
        else:
            assert party==key and sorted(re.findall(r"P\d+",cast))==sorted(re.findall(r"P\d+",key))
            assert f" A{len(active)+1} W0 P1 L0 D2 R2 "in row
    assert lights[0]>lights[1]>lights[2]==0,lights

class Last(unittest.TestCase):
    def test_full(self):
        import last_orbit as w
        import crane_return
        import flight_road
        import plum_field
        room=json.loads((PROJ/"data/map.json").read_bytes())["M453"]
        import votive_road,valley_road,last_roads,falling_glaze,morning_root
        room=plum_field.original(votive_road.original(valley_road.original(last_roads.original(falling_glaze.original(morning_root.original(room))))))
        room=flight_road.original(room)
        room=crane_return.original(room)
        prior=w.original(room)
        self.assertEqual({n for n,v in prior["event"].items()if v!=room["event"][n]},{"#3#"})
        seq=w.route(prior)
        self.assertEqual([seq[i]["gid"]for i in (15,32,46)],[167,168,169])
        self.assertEqual(w.route(room)[:34],seq[:34])
        self.assertEqual(w.route(room)[43:51],seq[36:44])
        self.assertEqual(w.route(room)[56:],seq[46:])
        data={"M453":prior}
        for _ in range(2):
            w.stage(data)
            self.assertEqual(data["M453"],room)
    def test_depleted(self):
        self.assertEqual(last("swapped"),(30,15,[104,105,106,107],1))
        self.assertEqual(last("six"),(15,29,[101,105,106,107],0))
        self.assertEqual(last("sixcancel"),(15,15,[104,105,106,107],0))
        for tag in ("firstcancel","backout"):
            self.assertEqual(last(tag),(15,15,[104,105,106,107],1))

if __name__=="__main__":
    if "--engine"in sys.argv:
        for k in sys.argv[2:]:engine(k)
    else:unittest.main()
