"""Second transition, including the shape of a genuine slot-zero trade."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest
import playbot
from test_pearl_road import CAMP,FULL,check,OUT,PROJ

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
PARENT={"linked":"all","traded":"mixed"}
CASES="full old shifted linked traded stop prior replay"
IDLE={"prior","replay"}
LEGACY={"old","shifted","traded"}
POSITIONS=("freed341","freed1218","freed2142","stars678","stars2472","age410","age1633")

def engine(k):
    assert k in CASES.split()
    name="hour_"+k
    flags=CAMP+",G1178,G1179,G1180,G1181,G1183,G1184,G1187,G1190,G1191,G1227=179,G1189=8"
    args=[name,"clock 13.0","encinc 0"]
    lead,party,loc="P100",FULL,("M453",46,13)
    slot=None
    if k in LEGACY:
        flags=flags.replace("G1801,","")+",G1160="+("225"if k=="shifted"else"240")
        party="P101,P102,P103"
        if k=="shifted":lead="P104"
    if k in IDLE:flags+=",G1195,G1192"
    if k=="replay":flags+=",G1193,G1194,G1196,G1197"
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
    else:steps+=["until G1193 638510","wait 368"]
    steps+=[TRACE,"shot "+name+"_end","wait 736"]
    if slot:
        with slot.open("xb")as f:f.write(raw)
    try:
        _,late=playbot._launch(name,*loc,steps,vars_=flags,lead=lead,party=party,lv="69",
            hidden=True,laptop=True,quiet=True,fast=k!="old",choice="0,0,1",extra=args,secs=752)
        assert not late
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)

def verify(k):
    s=check("hour_"+k)
    if k=="old":assert "[RT] HEAR "in s and "-rtfast"not in s and "HEAR CUT"not in s
    if k in PARENT:assert "LOADSAVE done"in s
    rows=dict(re.findall(r"^\[HOUR\] (\w+) (.+)$",s,re.M))
    print(k,*rows.values(),sep="\n",flush=True)
    assert "The debate:"not in s and "One of her eight shields breaks"not in s
    clear=" A0 C0 W0 P0 D0 R0 U0 E0"
    assert rows["final"].endswith(clear)
    if k in IDLE:
        assert len(rows)==1 and "wings of smoke"not in s and "glade dissolves"not in s
        return
    before=225 if k=="shifted"else 240 if k in LEGACY else 0
    after=255-before if before else 0
    hit=4 if k=="traded"else 8
    assert rows["final"].startswith(f"M453 G111")
    assert f" H{hit} "in rows["final"]
    assert s.index("Seduced Champion")<s.index("sit down in the poppies")<s.index("glade dissolves")<s.index("Look how you end")<s.index("Body of Damned Time")
    assert ("Party B steps in"in s)==bool(before)
    assert re.search(r"\[RT\] order now: .*Body of Damned Time",s)
    assert s.count("VICTORY!")>=2
    assert rows['handoff'].endswith(clear) and rows['release'].endswith(clear)
    if k=="stop":assert rows["interrupt"].endswith(clear)
    assert f"B{before} H{hit}"in rows["handoff"] and f"B{after} H{hit}"in rows["release"]
    for tag in POSITIONS:
        row=rows[tag]
        freeing=tag.startswith("freed")
        mask=before if freeing else after
        assert row.startswith(f"M453 G110000 B{mask} H{hit} ") and row.endswith(" U1 E0")
        party,cast=row.split()[4:6]
        assert party==("P104P101P102P103"if freeing and k=="shifted"else team_for(mask))
        assert s.count("bot_hour_"+k+"_"+tag+".raw")==1
        if freeing:
            assert cast=="-"and " A3 C2 W0 P1 D0 R0 "in row
        else:
            n=len(party)//4
            assert len(cast)==len(party)and ''.join(sorted(re.findall(r"P\d+",cast)))==party
            silver=0 if tag=="stars678"else n
            assert f"A{n} C0 W0 P2 D{silver} R{silver} "in row
    def pos(tag,who):
        line=re.search(r"^\[HOUR-ACTOR\] "+tag+" "+who+r" \S+ (.+)$",s,re.M)
        return list(map(float,line[1].split()))
    assert pos("freed2142","empress")[1]-pos("freed341","empress")[1]>.56
    assert pos("freed2142","east")[0]-pos("freed2142","west")[0]>3.75

class Time(unittest.TestCase):
    def test_recover(self):
        import damned_time as w
        import last_orbit, crane_return
        def before_mask(room):
            import flight_road
            import plum_field
            import votive_road,valley_road,last_roads,falling_glaze,morning_root
            return last_orbit.original(crane_return.original(flight_road.original(plum_field.original(votive_road.original(valley_road.original(last_roads.original(falling_glaze.original(morning_root.original(room)))))))))
        room=before_mask(json.loads((PROJ/"data/map.json").read_bytes())["M453"])
        prior=w.original(room)
        self.assertEqual({n for n,v in prior["event"].items()if v!=room["event"][n]},{"#3#"})
        seq=w.route(prior)
        self.assertEqual([seq[i]["gid"]for i in (15,24,38)],[167,168,169])
        self.assertEqual(w.route(room)[:17],seq[:17])
        self.assertEqual(w.route(room)[21:24],seq[18:21])
        self.assertEqual(w.route(room)[32:],seq[24:])
        self.assertEqual(w.route(room)[20],w.beat("end")[0])
        self.assertEqual(w.route(room)[31],w.beat("end")[0])
        data={"M453":prior}
        for _ in range(2):
            w.stage(data)
            self.assertEqual(data["M453"],room)
    def test_split(self):
        import damned_time as w
        import last_orbit, crane_return
        def before_mask(room):
            import flight_road
            import plum_field
            import votive_road,valley_road,last_roads,falling_glaze,morning_root
            return last_orbit.original(crane_return.original(flight_road.original(plum_field.original(votive_road.original(valley_road.original(last_roads.original(falling_glaze.original(morning_root.original(room)))))))))
        room=before_mask(json.loads((PROJ/"data/map.json").read_bytes())["M453"])
        seq=w.route(room)
        for i in [0]+[n for n in range(256) if bin(n).count("1")==4]:
            actions=[c["cmdblocks"][int(bool(i))]for c in seq[21:24]]
            self.assertEqual([len(arm)for arm in actions],[int(bool(i))]*3)
            if i:
                self.assertIn("fSwapAll()",actions[0][0]["code"])
                self.assertIn("Party B steps in",actions[1][0]["text"])
                self.assertIn("fFight()",actions[2][0]["text"])
        self.assertEqual(team_for(30),"P100P105P106P107")
        self.assertEqual(team_for(15),"P104P105P106P107")
def team_for(mask):
    return ''.join("P10"+str(i)for i in range(8) if not mask&(1<<i))

if __name__=="__main__":
    if "--engine"in sys.argv:
        for k in sys.argv[2:]:engine(k)
    else:unittest.main()
