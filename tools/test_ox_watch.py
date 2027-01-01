"""Native Check controls at Ukita's watch, plus a private pending-rite save."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

ROOT=Path(__file__).resolve().parents[1]
MAP=ROOT/"_tools/rpgcobo-tool/project/data/map.json"
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
STORY="G442,G444,G446,G456,G464,G1162=1"


class UkitaTests(unittest.TestCase):
    def test_only_accepted_wait_changes(self):
        from copy import deepcopy
        import ox_watch as ox
        from pack_voices import key
        live=json.loads(MAP.read_bytes())["M242"]
        raw=ox.original(live,"M242")
        test={"M242":deepcopy(raw)}
        ox.stage(test)
        once=deepcopy(test)
        ox.stage(test)
        self.assertEqual(test,once)
        self.assertEqual(raw,ox.original(test["M242"],"M242"))
        before=ox.night(raw)
        after=ox.night(test["M242"])
        self.assertEqual(after[:5],before[:5])
        self.assertEqual(after[5],ox.WAIT)
        self.assertEqual(after[6],dict(before[5],rtKeepClock=True))
        self.assertEqual(after[7:],before[6:])
        self.assertEqual(key("",after[6]["text"]),"1272573772")
        ukita=test["M242"]["event"]["#14#"]["page"][1]["cmdblock"]
        self.assertEqual(key(ukita[0]["name"],ukita[0]["text"]),"2842611")
        self.assertEqual(ukita[1]["cmdblocks"][1],[])
        self.assertEqual(raw["event"]["#16#"],test["M242"]["event"]["#16#"])
        self.assertEqual(ox.original({"event":{}},"M445"),{"event":{}})


    def test_rite_gate_and_original_dialogue(self):
        from copy import deepcopy
        import mask_rite as mask
        import ox_watch as ox
        from pack_voices import key
        live=json.loads(MAP.read_bytes())["M242"]
        raw=mask.original(ox.original(live,"M242"),"M242")
        test={"M242":deepcopy(raw)}
        mask.stage(test)
        ox.stage(test)
        once=deepcopy(test)
        mask.stage(test)
        ox.stage(test)
        self.assertEqual(test,once)
        self.assertEqual(mask.original(ox.original(test["M242"],"M242"),"M242"),raw)
        page=test["M242"]["event"]["#16#"]["page"][1]
        self.assertEqual([(d["lvar"],d["rvar"]) for d in page["reqs"]],[("G458",True),("G448",False)])
        start,voice,end,guard=page["cmdblock"]
        self.assertEqual(key(voice["name"],voice["text"]),"-435952488")
        self.assertEqual([start["code"],end["code"]],[mask.WATCH+'"voice");',mask.WATCH+'"end");'])
        self.assertEqual(guard["reqs"],[{"lvar":"G456","op":"==","rvar":True}])
        menu=guard["cmdblocks"][0][0]
        self.assertEqual(menu["text1"],"Leave it.")
        self.assertEqual(menu["cmdblocks"][1],[])
        rite=menu["cmdblocks"][0]
        self.assertEqual([c["code"] for c in rite if "code" in c],
            [mask.WATCH+'"'+s+'");' for s in ("rite","water","face","end")])
        self.assertEqual([key(c["name"],c["text"]) for c in rite if "text" in c],
            ["-507268274","-460959164"])
        self.assertTrue(rite[4]["zoom"])
        self.assertEqual(rite[4]["act"],"think")
        self.assertEqual((rite[-2]["lvar"],rite[-2]["rvar"]),("G458",False))
        self.assertEqual(rite[-1],mask.page(raw,16)[1]["cmdblocks"][0][0]["cmdblocks"][0][-1])


    def test_surface_and_support(self):
        import numpy as np
        import human_fit as fit
        base="native_environment/"
        pail=fit.mesh(base+"field_pail")[0]
        rim=pail.points[pail.points[:,1]>.410]
        self.assertTrue(len(rim))
        for model,y in (("barrel_mirror",.395),("barrel_ripple",.399)):
            shape=fit.mesh(base+model)[0]
            p=shape.points/32.
            self.assertLess(np.linalg.norm(p[:,(0,2)],axis=1).max(),.201)
            self.assertGreater(y+p[:,1].min(),.391)
            self.assertLess(y+p[:,1].max(),rim[:,1].min())
            a,b,c=p[np.concatenate(shape.faces)].transpose(1,0,2)
            self.assertGreater(np.cross(b-a,c-a)[:,1].min(),0.)
        self.assertTrue(all(len(b["keys"])==161 for b in fit.motion(base+"barrel_look")))
        for role,clip,count in (("trav_shizue","barrel_look",161),("side_ijako","sleet_kneel",74)):
            size=.01125*np.array(fit.table("native_chara/roster.json")[role]["proportions"])
            shoes=fit.mesh(fit.person(role,runtime=True)[1]["path"])[0]
            low=shoes.points[:,1]<10
            weights=shoes.weights()[low]
            for f in range(count):
                world=fit.frame(base+clip,f)
                p=fit.skin(shoes.points[low],weights,shoes.bones,world)*size
                height=p[:,1].min()+(.0054 if role=="side_ijako" else .0004)
                self.assertTrue(0<=height<.0012,(role,f,height))


WATCH="watch615 watch1711 watch2624".split()
RITE="voice466 rite372 rite1138 rite1931 water740 water1503 face487 face1639".split()


def run(label,case):
    import playbot
    assert re.fullmatch(r"[a-z0-9]+",label)
    tag="barrel_"+label+"_"+case
    hour={"early":1.31,"late":2.79}.get(case,13.0)
    extra=[tag,"clock "+str(hour),"clockspeed 0","encinc 0"]
    flags=STORY
    mid,x,z="M242",66,14
    approach=["face 66 16","wait 700",TRACE,"hold z 83"]
    barrel=["face 60 17","wait 692",TRACE,"hold z 119"]
    done=["until G448 18900","wait 1683",TRACE]
    dest=None
    if case in ("stock","day","early","late"):
        choice="1,0"
        steps=["wait 3207",*approach,"wait 2525",*approach,"until G458 21500","wait 7180",TRACE]
        if case=="day":
            path=Path("tmp")/("watch_"+uuid.uuid4().hex+".bin")
            extra.append("oxsave "+path.as_posix())
            choice+=",1,0"
            steps+=["warp M903 27 22","wait 1891","warp M242 60 15","wait 3755",
                    *barrel,"wait 3054",*barrel,*done]
    elif case=="reload":
        mid,x,z="M903",27,22
        flags="G000"
        choice="0"
        data=(OUT/("barrel_"+label+"_day")/"state.bin").read_bytes()
        saves=Path(playbot.TOOL)/"savedata"
        saves.mkdir(exist_ok=True)
        dest=next(p for i in range(90,97) if not (p:=saves/f"save{i:03d}.bin").exists())
        extra.append("loadsave "+dest.stem[4:])
        steps=["untilmap M242 30000","wait 3678",TRACE,"goto 60 15 4237","wait 701",*barrel,*done]
        with dest.open("xb") as f:f.write(data)
    else:
        assert case in ("full","absent","cut")
        mid,x,z="M903",27,22
        flags+=",G458"
        if case=="absent":flags=flags.replace(",G456,G464","")
        choice="0"
        # Form the party before entering the courtyard, as on an ordinary visit.
        steps=["wait 3381",TRACE,"warp M242 60 15","wait 3755",*barrel]
        steps+=["wait 3638",TRACE] if case=="absent" else done
    try:
        _,late=playbot._launch(tag,mid,x,z,steps,lead="P103",lv="37",
            vars_=flags,choice=choice,hidden=True,laptop=True,fast=True,quiet=True,secs=126,extra=extra)
        assert not late
    finally:
        if dest and dest.exists() and dest.read_bytes()==data:dest.unlink()
    if case=="day":
        src=Path(playbot.TOOL)/path
        if src.exists():
            (OUT/tag/"state.bin").write_bytes(src.read_bytes())
            src.unlink()


def verify(label,case):
    tag="barrel_"+label+"_"+case
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|BOT evalf .* threw|NOT set|NOT reached|Forest (?:field|cast) unavailable",log)
    marks=re.findall(r"^\[OX\] M242 D(-?\d+) (\w+) H(\S+) A(\S+) G(\d+) N(\d+) X.* B(\d)$",log,re.M)
    print(tag,marks)
    assert marks and all(row[-1]=="0" for row in marks)
    expected=RITE
    if case in ("stock","day","early","late"):
        assert marks[0]==marks[1] and marks[0][0]=="14",marks
        assert marks[0][4:]==("010","0","0") and marks[2][4:]==("110","0","0")
        assert abs(float(marks[0][3])-{"early":1.31,"late":2.79}.get(case,13.0))<.001
        assert "CHOICE 1: Not now." in log and "CHOICE 0: Wait for night." in log
        assert log.count("MSG : Night. The courtyard is very still.")==1
        if case=="stock":
            assert marks[2][1:4]==("Boar","22.000","22.000")
            return
        if case=="day":
            assert marks[2][1:4]==("Ox","2.000","26.000")
            assert "[OX-SAVE] M242" in log and (OUT/tag/"state.bin").stat().st_size>512
            assert "CHOICE 1: Leave it." in log and all(row[0]=="16" for row in marks[3:5])
            assert all(row[4:6]==("110","0") for row in marks[3:5])
            expected=WATCH+RITE
        else:
            expected=WATCH
            assert marks[2][1]=="Ox" and marks[2][1:4]==marks[0][1:4]
    elif case=="reload":
        assert "LOADSAVE done on M242" in log and marks[0][1:5]==("Ox","2.000","26.000","110")
        assert marks[1][0]=="16"
    elif case=="absent":
        expected=RITE[:1]
        assert all(row[4:6]==("100","0") for row in marks)
        assert "Only someone who walks with the dead" in log
    elif case=="cut":
        expected=RITE[:3]
        assert "[OX-CUT] owner0 light0 hero1" in log
    if case in ("day","reload","full","cut"):
        assert marks[-1][4:6]==("011","1")
        assert log.count("A ghost that lies.")==1 and log.count("Look in the water, Shizue. No face.")==1
    if case in ("full","absent","cut"):
        assert marks[0][0]=="16"
    crew=re.findall(r"\[OX-TEAM\] T(\S+)",log)
    if case in ("full","absent","cut"):
        assert crew[0]==crew[1]
        crew=crew[1:]
    assert len(crew)==len(marks) and len(set(crew))==1
    if case=="full":assert sorted(crew[0].split(","))==["P10"+str(i) for i in range(8)]
    shots=re.findall(r"^\[OX-SHOT\] (\w+) D(\d+) C(\d+) P(\d+) U(\w+) I(\S+) B(\d+) N(\d+) A(\S+) T(\S+)$",log,re.M)
    assert [row[0] for row in shots]==expected,shots
    for name,event,cast,props,u,j,hidden,light,hour,team in shots:
        rite=name in RITE[1:]
        assert event==("14" if name in WATCH else "16")
        assert (cast,props)==("4" if rite else "3","3")
        assert (u,j)==("side_ukita","side_ijako" if rite else "-")
        assert hidden==light=="1" and team==crew[0]
        assert (OUT/tag/(tag+"_"+name+".png")).stat().st_size>4096
    exits=re.findall(r"^\[OX-EXIT\] V(\d) L(\d) T(\S+)$",log,re.M)
    assert exits and all(row==("0","0",crew[0]) for row in exits)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":run(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
