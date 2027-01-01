"""White flag, crew, callback, cliff and hidden-door regressions."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import beach_terms as d
import playbot
from test_garden_night import OUT, PROJ, SAVE
from test_squid_retreat import BASE as STORY, TRACE as FLEE

BASE=STORY+",G386"

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CASES=("accept reject unbarred cove closed first instead prior after promise late absent other "
       "screen leave row fight bolt").split()


def route(k):
    def new(x,z,steps,answer="",flags="",party="",mid="M225"):
        return (mid,x,z),steps,answer,True,12.,party,flags,[]
    def load(mid,seed,steps,answer=""):
        return (mid,seed),steps,answer,True,0.,"","",[]
    beach=["goto 62 18 7400","wait 6820",TRACE]
    door=["face 94 26","wait 690",TRACE,"hold z 88"]
    east=["goto 93.88 20 18300","goto 93.88 24 6400",TRACE]
    under=door+["untilmap M227 25100","wait 5710"]
    inner=["hold right 1700","wait 11770"]
    if k=="accept":return new(54,18,beach,"0")
    if k=="reject":return new(73,18,["hold left 1540","wait 16310",TRACE],"1","G293=8,G294=3","P106,P105,P101")
    if k=="unbarred":return load("M225","accept",east+door+["wait 4590"],"1")
    if k=="cove":return load("M225","unbarred",under,"0")
    if k=="closed":return load("M225","reject",east+door+["wait 4300"])
    if k=="first":return new(67,24,inner,"0",mid="M227")
    if k=="instead":return load("M227","first",["goto 36 24 17500",TRACE,"hold left 1830",
                                 "untilmap M226 25600","wait 7400"],"1")
    # These two save slots can also be populated under the previous build.
    if k in ("prior","after"):
        return new(54,18,["wait 640"],"","G397" if k=="prior" else "G400,G401,G402,G414,G415")
    if k=="promise":return load("M225","prior",beach+east+door+["wait 5540"],"1")
    if k=="late":return load("M225","after",beach)
    if k=="absent":return new(54,18,beach+["goto 73 18 6800"],"","G1321")
    if k=="other":return new(67,24,inner,"","G1321",mid="M227")
    if k=="screen":return new(50,23,["face 50 25","wait 670",TRACE,"hold z 62","wait 4680",TRACE,"hold z 73","wait 3920"])
    if k=="leave":return new(31,12,["face 31 14","wait 530",TRACE,"hold z 79","wait 4810"],"1")
    if k=="row":return load("M225","leave",["face 31 14","wait 651",TRACE,"hold z 80","untilmap M221 29300","wait 5310"],"0")
    if k=="bolt":return ("M227","first"),[FLEE,"hold right 1760","wait 31200"],"1",True,0.,"","",["leave_shrine"]
    if k=="fight":return load("M227","first",["hold right 1760","untilmap M220 146000","wait 21600"],"1")
    raise ValueError(k)
def engine(k):
    name="isle_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("isle_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("isle_"+seed)/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead="P104" if k in ("reject","closed","absent","other") else "P101",lv="82",party=party,
                 hidden=True,laptop=k in ('reject','closed','first','absent','late','row','instead','pass'),quiet=True,fast=True,extra=args,secs=401)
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


def states(b):
    return re.findall(r"^\[ISLE\] (M\d+) ([\d.]+) ([\d.]+) ([\d.]+) (\d+) (\w+) (\d+) O(\d+) D(-?\d+) H(\d+/\d+)$",b,re.M)


def verify(k):
    path=OUT/("isle_"+k)
    b=(path/"log.txt").read_text(errors="replace")
    rows=states(b)
    first,last=rows[0],rows[-1]
    print(k," ".join(last),flush=True)
    assert "BOT finished" in b and (path/"state.bin").stat().st_size>1024
    assert "[WICKET-SAVE] "+last[0] in b and len(rows)>=2
    bad=re.findall(r"^.*(?:BOT jump|BOT STUCK|BOT detour|Exception in thread|BOT evalf .* threw|AN ERROR|NOT (?:set|reached)).*$",b,re.M)
    assert not bad,bad[:3]
    assert "(auto):" not in b
    where,_,choices,*_=route(k)
    if len(where)==2:
        src=(OUT/("isle_"+where[1])/"log.txt").read_text(errors="replace")
        prev=states(src)[-1]
        assert "LOADSAVE done" in b and prev[0]==first[0]==where[0] and prev[4:6]==first[4:6],(prev,first)
        assert prev[7]==first[7] and prev[9]==first[9]
        if k not in ("promise","late"):assert prev[6]==first[6]
    assert all(s[5]==first[5] and s[9]==first[9] for s in rows)
    via=k in ("accept","reject")
    events=re.findall(r"^\[RT\] CHOICE (\d+)",b,re.M)
    expected=choices if k!="instead" else ""
    assert events==list(expected),events
    assert b.count("Captain Kakita. I'm Ryohei")==int(via)
    assert b.count("A white flag still flies")==int(k in ("first","fight","bolt"))
    assert b.count("is waiting for Captain Kakita")==int(k=="absent")
    assert b.count("Bring Captain Kakita")==int(k=="other")
    assert b.count("stat Katsuo the White Brother LV")==int(k in ("fight","bolt"))
    assert b.count("stat Ryohei the Eldest LV")==int(k in ("fight","bolt"))
    assert b.count("The order was the captain's head")==int(k=="fight")
    assert "And the brothers?" not in b
    if k=="fight":assert last[0]=="M220" and last[4]=="000111011" and last[7]=="219"
    elif via:assert last[4]==("110000000"if k=="accept"else"100000000")and last[6][0]=="0" and last[7]=="33"
    elif k=="screen":
        assert last[4]=="001000000" and b.count("Got the Emperor's Screen.")==1
        assert b.count("The wrecked crate. Empty now")==1
        items=re.findall(r"^\[ISLE-SCREEN\] (\d+)$",b,re.M)
        assert items==["0","0","1","1"],items
        _,first_check,second_check=re.split(r"\[RT\] BOT step \d+: hold,z,",b)
        empty="The wrecked crate. Empty now"
        assert empty not in first_check and empty in second_check
    else:assert first[4]==last[4] and first[7]==last[7]
    if k in ("unbarred","promise","cove","closed"):
        assert b.count("Footprints in the wet sand")==int(k=="closed")
        assert b.count("Ryohei's back door, in the cleft")==int(k!="closed")
        assert ("Unbarred, as promised."in b)==(k!="closed")
        assert last[0]==("M227" if k=="cove" else "M225")
    if k in ("promise","late"):assert all(r[6][0]=="0" for r in rows)
    if k=="bolt":assert "[SQUID-INTERRUPT] Flee locked" in b and "skill=Flee macro" not in b and "FORCE END................ 0" in b
    if k in ("first","other","bolt"):
        assert 32.<float(last[1])<34.6 and first[6]==last[6]=="11"
    if k=="instead":assert last[0]=="M226"
    if k=="absent":assert float(last[1])>35.
    if k=="reject":assert first[5].endswith("3P101") and first[9]=="8/3"
    if k=="row":assert last[0]=="M221"
    if k=="leave":assert last[0]=="M225"
    shots=re.findall(r"^\[ISLE-CAM\] (\w+) (\d) (\d) (\d)$",b,re.M)
    want={"accept":["meet995","shore883","shore2309"],
          "reject":["meet995","loose1050","cliff1274","cliff2490"],"cove":["inside1535"]}
    assert [r[0]for r in shots]==want.get(k,[]),shots
    for tag,man,capt,gate in shots:
        assert man==gate==("0" if k=="cove" else "1") and capt=="1"
        assert (path/f"isle_{k}_{tag}.png").is_file()
    if via:
        # First actor at each mark is Ryohei. Rear-slot Rensei has the
        # same field origin, so altitude does not identify the player.
        coords={}
        for tag,x,y in re.findall(r"^\[ISLE-FIT\] (\w+) ([\d.]+) ([\d.]+)",b,re.M):
            coords.setdefault(tag,(float(x),float(y)))
        assert coords["meet995"]==(33.,2.) and coords[shots[-1][0]][0]>36.
        assert all(y==2. for x,y in coords.values())


class ShoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        cls.e=maps["M225"]["event"]
        cls.s=maps["M227"]["event"]
        cls.gate=cls.e["#4#"]["page"][0]["cmdblock"][0]
        cls.boss=cls.s["#5#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]

    def test_older_meetings(self):
        self.assertEqual(self.e["#3#"]["reqs0"],self.gate["reqs"])
        self.assertEqual(self.e["#3#"]["spawndist"],5)
        self.assertEqual(self.s["#4#"]["spawndist"],5)
        for i in range(64):
            done=i>=4
            saw,peace=bool(i&1),bool(i&2)
            flags=dict(zip(("G396","G397","G400","G401","G415","G402"),
                           (bool(i & 1<<j) for j in range(6))))
            def accepts(reqs):
                return all(r["op"]=="==" and flags[r["lvar"]]==r["rvar"] for r in reqs)
            self.assertEqual(accepts(self.gate["reqs"]),not (saw or peace or done))
            self.assertEqual(accepts(self.e["#6#"]["page"][1]["reqs"]),peace)
            self.assertEqual(accepts(self.s["#4#"]["reqs0"]),not (peace or done))
            self.assertEqual(accepts(self.boss[1]["reqs"]),not done)

    def test_flag_leaves_after_answer(self):
        seq=self.gate["cmdblocks"][0]
        first=seq[0]["cmdblocks"][0]
        self.assertIn('members.find',first[0]["code"])
        self.assertEqual(first[1]["cmdblocks"][0][-1],dict(cmd="cmd_ret"))
        self.assertEqual(first[-2:],d.beat("meet",1580))
        grant,no=seq[5]["cmdblocks"]
        self.assertEqual(grant[3:],d.beat("shore",3480)+[d.setv("G397")])
        self.assertEqual(no[3:],d.beat("loose",1490)+d.beat("cliff",3480))
        self.assertEqual(seq[6],d.setv("G396"))
        cove=self.e["#6#"]["page"][1]["cmdblock"][-1]["cmdblocks"][0]
        self.assertEqual(cove[:2],d.beat("inside",2240))
        self.assertEqual(cove[2]["dest"],dict(mapid="M227",pos=[28.,None,12.5,0.]))

    def test_decision_precedes_painting(self):
        steps=self.boss[1]["cmdblocks"][0]
        self.assertEqual(steps[0],d.ROSTER)
        self.assertEqual(steps[1]["reqs"],[d.flag("W",False)])
        self.assertEqual(steps[2]["reqs"],[d.flag("G396",False),d.flag("G397",False)])
        choice=steps[2]["cmdblocks"][0][1]
        self.assertEqual(choice["text1"],"Face both brothers.")
        self.assertFalse(choice["cmdblocks"][1])
        for back in (steps[1]["cmdblocks"][0],choice["cmdblocks"][0]):
            self.assertIn("33.55,12.",back[-4]["code"])
            self.assertEqual(back[-3:],[d.wait(1550),d.setv("G414",False),dict(cmd="cmd_ret")])
        import white_sash
        self.assertEqual(steps[3],white_sash.cue("ink"))
        self.assertIn("painting a charm",steps[4]["text"])
        self.assertEqual(steps[5],white_sash.cue("end"))
        self.assertEqual(self.boss[8]["reqs"],[d.flag("G397")])
        self.assertEqual(self.s["#6#"]["page"][1]["reqs"],[d.flag("G400"),d.flag("G412",False)])

    def test_screen_press(self):
        page,empty,delivered=self.e["#5#"]["page"]
        self.assertEqual(page["cmdblock"][1]["itemid"],"I145")
        self.assertEqual(page["cmdblock"][-2:],[
            d.code("::rpgstage.searchpush = 0;"),d.setv("G398")])
        self.assertEqual(empty["reqs"],[d.flag("G398")])
        self.assertEqual(len(empty["cmdblock"]),1)
        self.assertEqual(empty["cmdblock"][0]["text"],
                         "The wrecked crate. Empty now; the screen is in the hold.")
        self.assertEqual(delivered["reqs"],[d.flag("G398"),d.flag("G402"),d.flag("NUM_I145",0)])
        expected=deepcopy(empty)
        expected["reqs"]=delivered["reqs"]
        expected["cmdblock"][0]["text"]="The wrecked crate is empty."
        self.assertEqual(delivered,expected)
        for recovered in (False,True):
            for reported in (False,True):
                for quantity in (0,1,2):
                    state=dict(G398=recovered,G402=reported,NUM_I145=quantity)
                    active=next(p for p in (delivered,empty,page) if all(
                        c["op"]=="==" and state[c["lvar"]]==c["rvar"] for c in p.get("reqs") or []))
                    self.assertIs(active,page if not recovered else delivered if reported and not quantity else empty)

    def test_generation(self):
        import gen_maps
        import squid_retreat
        maps={"M225":{"event":gen_maps.heavenly_sheen_isle()[1].ev},
              "M227":{"event":gen_maps.squid_shrine_2()[1].ev}}
        squid_retreat.stage(maps)
        d.stage(maps)
        once=deepcopy(maps)
        squid_retreat.stage(maps)
        d.stage(maps)
        self.assertEqual(maps,once)
        self.assertEqual(maps["M225"]["event"]["#5#"]["page"], self.e["#5#"]["page"])
        for m,n,r in (("M225","#3#",d.FLAG),("M227","#4#",d.SENTRY)):
            self.assertEqual(maps[m]["event"][n]["reqs0"],r)
        marker=(PROJ/"plugin/rokugan/RokuganMarkerData.sk").read_text("utf8")
        rows=[s for s in marker.splitlines() if s.strip().startswith('["M225", 31.0, 9.0, ')]
        self.assertEqual(len(rows),2)
        for row in rows:
            for r in d.FLAG:
                self.assertIn(json.dumps([r["lvar"],"==",False]),row)


if __name__=="__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Specify --engine or --verify and all, or one or more cases")
    for k in CASES if sys.argv[2]=="all" else sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
