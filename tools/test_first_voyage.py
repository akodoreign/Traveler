"""M220 order and negotiation, M221 first crossing. Slots are private and unoccupied."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE


BASE=("G060=12,G300,G301,G302,G303,G305,G307,G308,G309,G310,G311,G312,G313,G315,G316,G319=1,"
      "G320,G321,G329,G332,G333,G334,G335,G338,G339,G341,G343,G344,G345,G346,G347,G352,G354,G355,"
      "G356,G357,G358,G361,G362,G371,G377,G378,G379,G380,G381,G383,G384")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
ASSIGN={"yes","captain","rear","notyet","vacant","reserve","old","early","joined","waited","without"}
ALLIANCE={"ally","alone","accept","refuse","visitor","spare","pact","lone","delegated"}
SAIL={"launch","board","sea","row","single","party","sails","return","reride","second","reenter"}
RETURN={"joined":"waited","accept":"captain","refuse":"rear","board":"refuse","launch":"accept",
        "resumed":"yes","prior":"old","reminder":"resumed","accepted":"without","reride":"launch","visitor":"accepted","delegated":"accepted","reenter":"visitor"}
READ={"resumed","prior","accepted"}
PAUSE={"yes","old","without"}
ONBOARD={"launch","board","sea","row","single","party","return"}
OUTSIDE={"vacant","reserve","waited","visitor","spare","sails","second","without","delegated","reenter"}
CROSS=["goto 39.8 20.10 5100","wait 450","goto 87.7 20.1 38100","wait 580",
       "goto 88 17.15 5950","wait 840"]
BACK=["goto 86 20.3 6110","wait 522","goto 37.2 20.3 41000","wait 545",
      "goto 37 18.50 4550","wait 630"]


def engine(k):
    assert k in ASSIGN|ALLIANCE|SAIL|READ|{"reminder"}
    name="sailor_"+k
    path=Path("tmp")/("first_voyage_"+uuid.uuid4().hex+".bin")
    pause=path.with_suffix(".pause")
    args=[name,"encinc 0","wicketsave "+path.as_posix()+" 1"]
    if k in PAUSE:args.append("portpause "+pause.as_posix())
    captain,crew="P101",""
    start=("M220",36,21.61)
    plan=["wait 11770" if k in ASSIGN else "wait 10850",TRACE]
    flags=BASE
    slot=None
    choose=""
    if k in RETURN:
        from hashlib import sha256
        raw=(OUT/("sailor_"+RETURN[k])/("pause.bin" if k in READ else "state.bin")).read_bytes()
        print("Restoring",RETURN[k],sha256(raw).hexdigest(),"before",k,flush=True)
        assert len(raw)>1024
        p=Path(playbot.TOOL)/"savedata"
        p.mkdir(exist_ok=True)
        slot=next(p/f"save{n:03d}.bin"for n in range(90,97) if not(p/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        start=("M903",17,11)
        flags="G000"
        with slot.open("xb")as f:f.write(raw)
        mid="M221"if k=="reride"else"M220"
        plan=["untilmap "+mid+" 40000","wait 11890",TRACE]
    else:
        args+=["money 247","clock 11.5"]
        if k in OUTSIDE:captain="P104"
        if k in ("reserve","spare","second"):flags+=",G1160=2"
        if k in ("rear","lone","row","party","pact","return"):
            captain,crew="P104","P101"
        if k=="party":crew="P100,P106,P107,P105,P103,P102,P101"
        if k in ALLIANCE:
            flags+=",G385,G1649,G1227=29"
            start=("M220",87.7,20.3)
        if k in SAIL:
            flags+=",G385,G388,G389,G1649,G1227=30,G1399=1"
            start=("M220",36.5,16.2) if k=="return"else ("M220",37,18.50)
        if k in ASSIGN:flags+=",G1227=28"
        if k=="early":flags=flags.replace(",G362","")
    if k in ASSIGN or k=="reminder":
        if k=="joined":
            plan+=["warp M220 36 21.6","wait 3100",TRACE]
        plan+=["face 36 24","wait 988",TRACE,"shot @name_guard","hold z 75"]
        if k in ("early","reminder"):plan+=["wait 3910",TRACE]
        elif k in ("notyet","waited"):
            choose="1"
            plan+=["wait 5820",TRACE]
        else:
            choose="0,0"if k in PAUSE else"0,1"
            plan+=["until G385 49810","untilmap M220 27000","wait 1840",TRACE]
    if k in ALLIANCE:
        if k in ("accept","refuse","visitor","delegated"):plan+=CROSS
        else:plan+=["goto 87.7 17.25 6250","wait 830"]
        plan+=["face 88 15","wait 822",TRACE,"shot @name_lord","hold z 77"]
        choose="0"if k in ("ally","accept","pact","delegated")else"1"
        plan+=["until G389 34000","untilmap M220 28100","wait 1520",TRACE]
    if k in SAIL and k!="reride":
        if k in ("launch","board","reenter"):plan+=BACK
        choose="0"
        if k=="return":plan+=["goto 36.5 8.50 8010","wait 621",TRACE,
                               "face 43 8.5","hold right 1440","wait 534",TRACE]
        else:plan+=["face 37 14","wait 875",TRACE,"shot @name_mooring","hold z 87"]
        plan+=["untilmap M221 44500","wait 8410",TRACE]
    plan+=["wait 2040",TRACE,"shot @name_end",SAVE,"wait 810"]
    if k in ASSIGN or k in ALLIANCE or k in SAIL-{"return","reride"} or k=="reminder":
        owner=8 if k in ALLIANCE else 13 if k in SAIL else 2
        shot=next(i for i,t in enumerate(plan) if t.startswith("shot @name_") and i and plan[i-1]==TRACE)
        args+=["boardcontact "+str(owner)+" "+str(plan[:shot].count(TRACE))]
    try:
        _,late=playbot._launch(name,*start,[x.replace("@name",name)for x in plan],vars_=flags,
                   choice=choose,lead=captain,party=crew,lv="40",hidden=True,laptop=True,
                   quiet=True,fast=True,extra=args,secs=184)
        assert not late
        for src,fn in [(path,"state.bin"),(pause,"pause.bin")][:2 if k in PAUSE else 1]:
            p=Path(playbot.TOOL)/src
            b=p.read_bytes()
            assert len(b)>1024
            (OUT/name/fn).write_bytes(b)
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)

def verify(k):
    log=(OUT/("sailor_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[BOARD\] (M.+)$",log,re.M)
    assert len(rows)>=2 and log.count("BOT finished")==1
    print(k,*rows,sep="\n",flush=True)
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|BOT detour|NOT reached|NOT set|\(auto\):|EventRunner ERROR",log)
    assert all(" E0 M1 U0 "in r for r in rows)
    def end(*fields):
        for f in fields:assert f in rows[-1],(f,rows[-1])
    def shot(*tags):
        for t in tags:assert log.count("[BOARD-ACT] "+t+" trav_rensei ")==1,t
    def face(i):
        assert any(" D"+str(i)+" "in r for r in rows)
    if k in OUTSIDE or k=="accepted":end(" C0P104 ")
    if k in ("reserve","spare","second"):end(" L2 ")
    if k in ("joined","rear","refuse","board","row","lone","pact","return"):
        end(" C0P1041P101 ")
    if k=="party":end(" C0P1041P1002P1063P1074P1055P1036P1027P101 ")
    if k in RETURN:assert "LOADSAVE done" in log
    if k in ASSIGN or k=="reminder":face(2)
    if k in ALLIANCE:face(8)
    if k in SAIL-{"reride","return"}:face(13)
    if k=="return":assert log.count("The deck of your ship.")==1
    did=k in ("yes","captain","rear","old","without","joined","vacant","reserve")
    assert log.count("The pirate captain's head.")==int(did)
    assert log.count("Objective: the docks.")==int(did or k in READ)
    assert log.count("The Emperor will receive a new gift")==int(did)
    assert log.count("Ship travel unlocked:")==int(did)
    assert log.count("[PORT-PAUSE] M220 O185 W1 S1029")==int(k in PAUSE)
    assert log.count("Rested. HP and MP restored.")==int(k in PAUSE)
    if k not in ("old","without"):
        assert "My lady expects a head, Kakita-sama." not in log or k=="reminder"
        xp=re.findall(r"^\[BOARD-STAT\] (.+)$",log,re.M)
        assert len(xp)>=2 and all(" U0"in s for s in xp),xp
        assert len(set(xp))==1 or k=="joined",xp
    assert log.count("CHAPTER 3 - The White Squid.")==int(did or k in ("notyet","waited"))
    assert log.count("The ship's master marks the sea chart:")==int(k in ALLIANCE)
    assert log.count("Mostly the bits underneath, captain.")==int(k in ONBOARD)
    if k in ASSIGN and not did:
        end(" G00000 W0 "," O185 "if k in ("notyet","waited")else" O28 ")
    if did or k in READ or k=="reminder":
        end(" M1 U0 "," G10000 W1 O29 S0 ")
        if did and k not in ("old","without"):shot("commission618","crew310","captain488","rival199")
    if k in ALLIANCE:
        joint=k in ("ally","accept","pact","delegated")
        end(" G10111 W1 O30 "if joint else" G10011 W1 O30 ")
        assert log.count("Two ships, then.")==int(joint)
        assert log.count("The Crane owe everyone.")==int(not joint)
        if k in OUTSIDE:
            assert "barge422 trav_haruki "in log and "chart1394 trav_haruki "in log
            assert log.count("alone511 trav_rensei ")==int(not joint)
            assert "ally792 trav_rensei "not in log
        else:shot("barge422","barge938","terms403","ally792"if joint else"alone511","chart1394")
    if k in SAIL:
        end("M221 "," W1 O30 "," S0 ")
        if k in OUTSIDE:end(" G10011 ")
        else:end(" G11111 "if k in ("launch","reride")else" G11011 ")
        if k in ONBOARD:
            shot("rail411","rail1362","roll708","sea460","all532","mostly407")
            for foot in ("footF","footN"):
                points=[]
                for mark in ("rail411","rail1362","roll708","mostly407"):
                    sample,=[line.split() for line in log.splitlines() if line.startswith("[DECK-FIT] "+mark+" "+foot+" ")]
                    points.append(tuple(map(float,sample[3:6])))
                assert all(abs(p[i]-points[0][i])<.002 for p in points for i in range(3)),(foot,points)
            for tag in ("rail1362","roll708","sea460","all532","mostly407"):
                check,=[line.split() for line in log.splitlines() if line.startswith("[GUNWALE] "+tag+" ")]
                outfit,=[line.split() for line in log.splitlines() if line.startswith("[CUFFS] "+tag+" ")]
                if outfit[2]=="trav_rensei_A100_4k":
                    assert outfit[3:]==["1","1","0"],outfit
                else:
                    assert outfit[3:]==["0","0","1"],outfit
                # Check the two measured cap heights at the curved stern.
                # Both wrists clear the local timber by the palm thickness.
                pose,=[l.split() for l in log.splitlines() if l.startswith("[BOARD-ACT] "+tag+" trav_rensei ")]
                for ix in [6,9]:
                    x,y,z=float(pose[ix][1:]),float(pose[ix+1]),float(pose[ix+2])
                    top=2.7378 if x<17.99 else 2.719
                    assert .012<y-top<.049 and 13.041<z<13.076,(tag,x,y,z,top)

class Boarding(unittest.TestCase):
    def test_chart_objective_survives_port_regeneration(self):
        import gen_maps as g
        from io import StringIO
        from unittest.mock import patch

        port = json.loads((PROJ / "data/map.json").read_bytes())["M220"]
        event = port["event"]["#8#"]
        before = deepcopy(event)
        output = {"M220": {"event": {"#8#": event}}}

        def scratch(path, mode="r", **options):
            if "w" in mode:
                return StringIO()
            return StringIO(Path(path).read_text(encoding="utf-8"))

        with patch.object(g, "open", scratch, create=True):
            for _ in range(2):
                g.objective_pass(output)
                self.assertEqual(event, before)
                body = event["page"][0]["cmdblock"]
                self.assertEqual([c["rvar"] for c in body if c.get("lvar") == "G1227"], [30])

    def test_rooms(self):
        import white_squid_port as q
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        rooms={mid:maps[mid] for mid in ("M220","M221")}
        before=deepcopy(rooms)
        for m,i in (("M220",2),("M220",8),("M221",1)):
            before[m]["event"][f"#{i}#"]=q.original(before[m]["event"],i)
        for _ in range(2):
            q.stage(before)
            self.assertEqual(rooms,before)
        self.assertEqual(rooms["M220"]["event"]["#2#"]["page"][1]["cmdblock"][:2],[q.CLEAR,*q.beat("invite")])
        self.assertEqual(rooms["M220"]["event"]["#8#"]["page"][0]["cmdblock"][:2],q.beat("barge",216))
        scene=(PROJ/"plugin/rokugan/RokuganFirstVoyage.sk").read_text(encoding="utf8")
        for name,shown,total in (("barge",1149,1365),("terms",449,535),("alone",552,912),("ally",822,1060),("chart",1432,1710)):
            self.assertIn('k=="%s"?%d.'%(name,shown),scene)
            def visit(body):
                for i,row in enumerate(body):
                    if row == q.beat(name)[0]:
                        yield body[i+1]["time"]
                    for block in row.get("cmdblocks",[]):
                        yield from visit(block)
            self.assertEqual(list(visit(rooms["M220"]["event"]["#8#"]["page"][0]["cmdblock"])),[total-shown])
        self.assertIn(q.flag("G1321"),rooms["M221"]["event"]["#1#"]["page"][1]["reqs"])

    def test_raw(self):
        import white_squid_port as q
        import gen_maps as g
        raw={"M220":{"event":deepcopy(g.crane_port()[1].ev)},
             "M221":{"event":deepcopy(g.ship_deck()[1].ev)}}
        previous=deepcopy(raw)
        q.stage(raw)
        q.stage(raw)
        for m,i in (("M220",2),("M220",8),("M221",1)):
            key=f"#{i}#"
            self.assertEqual(previous[m]["event"][key],q.original(raw[m]["event"],i))

    def test_accept(self):
        ev=json.loads((PROJ/"data/map.json").read_bytes())["M220"]["event"]
        quest=ev["#2#"]["page"][1]["cmdblock"][-1]
        self.assertEqual(quest["text1"],"Not yet.")
        self.assertFalse(quest["cmdblocks"][1])
        body=quest["cmdblocks"][0]
        self.assertEqual(body[-5]["code"],'::rpgvar["G1398"] = 1029;')
        self.assertEqual(body[-4]["text0"],"Rest and save.")
        self.assertEqual(body[-3]["code"],'::rpgvar["G1398"] = 0;')
        self.assertEqual(body[-1]["rvar"],29)
        self.assertEqual(str(ev).count(" = 1029;"),1)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine"else verify)(k)
