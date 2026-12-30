"""M453. Enter phase one directly or load a save made at the end of the debate."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

import playbot
from test_pearl_road import CAMP,FULL,check,OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
PARENT={"bound":"all","trade":"mixed","present":"heir"}
CASES="direct old bound trade present prior clear"
BITS={"direct":8,"old":0,"bound":8,"trade":4,"present":1,"prior":2,"clear":8}
IDLE={"prior","clear"}
LEGACY={"trade","old"}

def engine(k):
    assert k in CASES.split()
    name="ink_"+k
    flags=CAMP+",G1178,G1179,G1180,G1181,G1183,G1184,G1187,G1190,G1191,G1227=179,G1189="+str(BITS[k])
    args=[name,"clock 13.0","encinc 0"]
    party=FULL
    loc=("M453",46,13)
    slot=None
    if k in LEGACY:
        flags=flags.replace("G1801,","")+",G1160=240"
        party="P101,P102,P103"
    if k in IDLE:flags+=",G1195,G1192"
    if k=="clear":flags+=",G1193,G1194,G1196,G1197"
    if k=="direct":flags+=",G434,G421=1"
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
    if k in IDLE:steps+=["untilmap M453 53006","wait 6812"]
    else:steps+=["until G1192 526544","wait 368"]
    steps+=[TRACE,"shot "+name+"_end","wait 736"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(name,*loc,steps,vars_=flags,lead="P100",party=party,lv="69",
            hidden=True,laptop=True,quiet=True,fast=k!="old",choice="0,1",extra=args,secs=682)
        assert not late
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)

def verify(k):
    s=check("ink_"+k)
    def dialogue(phrase):
        printed=sum(phrase in line for line in s.splitlines() if line.startswith("[RT] MSG "))
        if k!="old":return printed
        keys=re.findall(r"^\[RT\] HEAR SAY (-?\d+) .*?"+re.escape(phrase),s,re.M)
        assert printed==2*len(keys),(phrase,printed,keys)
        for key in set(keys):assert s.count("[RT] HEAR END "+key+" ")==keys.count(key),key
        return len(keys)
    if k=="old":assert "[RT] HEAR "in s and "-rtfast"not in s and "HEAR CUT"not in s
    if k in PARENT:assert "LOADSAVE done"in s
    rows=dict(re.findall(r"^\[SMOKE\] (\w+) (.+)$",s,re.M))
    print(k,rows.get("final"),flush=True)
    assert "The debate:"not in s and "One of her eight shields breaks"not in s
    fog=dict(re.findall(r"^\[SMOKE-FOG\] (\w+) (\d+)$",s,re.M))
    assert set(fog)==set(rows)
    for role,value in fog.items():assert int(value)==(0 if role in {"final","released"}else 48),role
    end=rows["final"]
    assert end.startswith("M453 G1111") and " A0 K0 L0 W0 P0 V0 "in end
    assert " H"+str(BITS[k])+" "in end
    if k in IDLE:
        assert len(rows)==1 and "wings of smoke"not in s and "Seduced Champion"not in s
        return
    assert dialogue("She rises into the air on wings of smoke.")==1
    assert dialogue("Two samurai step out of the trees")==1
    assert dialogue("You’ll be my court.")+dialogue("You'll be my court.")==1
    assert ("Party B fights the second"in s)==(k in LEGACY)
    assert "A0 K0 L0 W0 P0 V0"in rows["released"]
    assert re.search(r"\[RT\] order now: .*Seduced Champion.*Seduced Champion",s)
    assert "VICTORY!"in s
    expected=f"M453 G1110000 H{BITS[k]} B{240 if k in LEGACY else 0} "
    for tag in ("lift438","lift1182","lift1962","vow819","swords461","swords1433","swords2351"):
        line=rows[tag]
        assert line.startswith(expected),line
        active=tag.startswith("swords")
        assert f"A{3 if active else 1} K{2 if active else 0} L{2 if k in ('direct','bound')else 1} W4 P5 V0"in line
        assert int(line.split(" I")[1])==int(k=="present")
        assert s.count("bot_ink_"+k+"_"+tag+".raw")==1
    def pos(tag,who):
        call=re.search(r"^\[SMOKE-ACTOR\] "+tag+" "+who+r" \S+ (.+)$",s,re.M)
        return list(map(float,call[1].split()))
    assert pos("lift1962","empress")[1]>pos("lift438","empress")[1]+.58
    for who in ("east","west"):
        assert pos("swords461",who)[2]-pos("swords2351",who)[2]>1.35

class First(unittest.TestCase):
    def test_opening(self):
        import smoke_court as w
        from damned_time import original as before_time
        import last_orbit, crane_return
        def before_mask(room):
            import flight_road
            import plum_field
            import votive_road,valley_road,last_roads,falling_glaze,morning_root
            return last_orbit.original(crane_return.original(flight_road.original(plum_field.original(votive_road.original(valley_road.original(last_roads.original(falling_glaze.original(morning_root.original(room)))))))))
        room=before_time(before_mask(json.loads((PROJ/"data/map.json").read_bytes())["M453"]))
        prior=w.original(room)
        self.assertEqual({n for n,v in prior["event"].items()if v!=room["event"][n]},{"#3#"})
        seq=w.route(prior)
        self.assertEqual([seq[i]["gid"]for i in (8,17,31)],[167,168,169])
        self.assertEqual(w.route(room)[15:],seq[8:])
        self.assertEqual(w.route(room)[:4],seq[:4])
        self.assertEqual(w.route(room)[13],seq[7])
        self.assertEqual(w.route(room)[14],w.beat("end")[0])
        data={"M453":prior}
        for _ in range(2):
            w.stage(data)
            self.assertEqual(data["M453"],room)

if __name__=="__main__":
    if "--engine"in sys.argv:
        for k in sys.argv[2:]:engine(k)
    else:unittest.main()
