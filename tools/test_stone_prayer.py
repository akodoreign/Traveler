"""Kneeling after MP restoration, the two cleansings and Leave."""
import re,json,sys,unittest
from pathlib import Path
import playbot
from test_garden_night import OUT,PROJ
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
BASE="G060=6,G500,G510,G519,G521,G522,G523,G546,G525,G529,G530,G533,G537,G580,G547,G581,G551,G1227=60,G1228=41"
ARMS={"dirty":0,"clear":0,"rest":1,"stop":1,"leave":2}


def engine(k):
    tag="kneel_"+k
    steps=["wait 6860",TRACE,"face 113 25","wait 865","hold z 72","wait 11943",TRACE,
           "shot "+tag+"_release","wait 634"]
    _,late=playbot._launch(tag,"M274",115,24.5,steps,vars_=BASE,lead="P103",party="P104",lv="42",choice=str(ARMS[k]),
        hidden=True,laptop=True,quiet=True,fast=True,extra=[tag,"encinc 0","clock 21.2"],secs=103)
    assert not late
    verify(k)


def verify(k):
    tag="kneel_"+k
    d=OUT/tag
    s=(d/"log.txt").read_text(errors="replace")
    assert "BOT finished"in s and not re.search(r"AN ERROR|NOT set|EventRunner ERROR|BOT evalf .* threw",s)
    active=ARMS[k]==1
    mana=re.findall(r"^\[STONE-MP\] (\w+) P103 (\d+)/(\d+) P104 (\d+)/(\d+)",s,re.M)
    assert len(mana)>=2 and mana[0][0]==mana[-1][0]=="field",mana
    a,b,c,e=map(int,mana[0][1:])
    assert a==c==0 and max(b,e)>0,mana
    assert all(tuple(map(int,row[1:]))==(b if active else 0,b,e if active else 0,e)for row in mana[1:]),mana
    print(tag,mana,flush=True)
    assert s.count("The camp shrine:")==1
    for line,yes in (("offering water clouds",k=="dirty"),("nothing in you for it",k=="clear"),
                     ("Shizue kneels.",active),("mask in her lap",False)):
        assert s.count(line)==int(yes),line
    rows=re.findall(r"^\[STONE\] (.+)$",s,re.M)
    assert len(rows)>=2 and rows[0].startswith("field G0 O60 M1 Q0 A0 P0 H0 T"+str(int(k=="dirty"))),rows
    assert rows[-1].startswith("field G0 O60 M1 Q0 A0 P0 H%d T0"%int(active)),rows
    if ARMS[k]==0:
        v=int(k=="dirty")
        assert rows[-1].endswith(" W%d"%v) and "cleanse: %d Taint lifted"%v in s
    shots=(["kneel495","kneel1703"]+(["cut"]if k=="stop"else["kneel3057","kneel3854"]))if active else[]
    assert [r.split()[0]for r in rows[1:-1]]==shots,rows
    for r,name in zip(rows[1:-1],shots):
        if name=="cut":assert " M1 Q0 A0 P0 H1"in r,r
        else:
            assert " G0 O60 M0 Q1 A1 P2 H1"in r,r
            assert (d/(tag+"_"+name+".png")).stat().st_size>4096
    print(tag,len(shots),rows[-1],flush=True)


class MP(unittest.TestCase):
    def test_actions(self):
        import stone_prayer as a
        room=json.loads((PROJ/"data/map.json").read_bytes())["M274"]
        f=a.original(room)
        b=a.body(f)
        self.assertEqual(b[0],dict(charaid="P000",cmd="cmd_hpmp",cmdtgt=11,hp1=True,op=1,pid="MP",val=100))
        self.assertIn("Shizue kneels",b[1]["text"])
        c=f["event"]["#10#"]["page"][0]["cmdblock"][1]["cmdblocks"]
        self.assertEqual(len(c),3)
        self.assertIn("cleanseTaint",str(c[0]))
        for _ in range(2):a.stage({"M274":f})
        self.assertEqual(f,room)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
