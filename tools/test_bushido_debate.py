"""Matsu debate and Kafu. --engine all runs in save / restore order.

invite truth pages garden wait uncover town uncle weak before due late legacy paid joined away postpone return tomorrow boundary dusk
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import bushido_debate as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def read_result(case):
    log=(OUT/("debate_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[DEBATE\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE="G489,G490,G491,G493,G495,G496,G497,G060=3,G1227=51"
def run(case, steps, x=52, z=31, start="M511", flags=BASE, save=None,
        extra=(), choice="0,1", party="", hour=15, lead="P103", lv="30"):
    import playbot
    name = "debate_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("debate_" + uuid.uuid4().hex + ".bin")
    args = ["debatetrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"debatesave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=355)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[DEBATE-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M511", choice="1", extras=()):

    import playbot
    payload = (OUT / ("debate_" + seed) / "state.bin").read_bytes()
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, [f"untilmap {mid} 28000", "wait 5610", CHECK, *steps],
                        17, 11, "M903", "G000", save=save, extra=["loadsave " + dest.stem[4:],"tank",*extras], party="", choice=choice)
        assert "LOADSAVE done on " in log and rows[0][0]==mid,(case,mid)
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()




def action(x,z,ms):
    return [f"face {x} {z}","wait 350","hold z 116",f"wait {ms}",CHECK]


START=["wait 2260",CHECK]
HOST=["talkto 52 34","wait 5360",CHECK]

SPEAK=["goto 48 40 8200","goto 48 42 6500","shot @name_floor",*action(48,44,13700)]
GIFT=["goto 51 48 9100","goto 49.6 51.8 10300","shot @name_stairs",*action(50,54,7300)]
TEA=action(78,28,5960)
CLUE=action(78,28,9200)
AWAIT=BASE+",G499,G1796=3,G1797=56,G1227=388"
EXIT=["goto 55 40 11200","goto 55 24 10700","goto 52 7 12900","untilmap M563 23500","wait 1930",CHECK]
SOUTH=["goto 74 16 12900","goto 74 1 10300","untilmap M560 25100","wait 2070",CHECK,
       "goto 74 34 21000","goto 74 26 10500","goto 76 28 7100","shot @name_arrive"]
DOOR=["goto 74 18 9300","goto 74 1 14200","untilmap M510 24000","wait 1740",CHECK]
HOME=["goto 74 68 12100","goto 74 79 11000","untilmap M560 28000","wait 1780",CHECK,
      "goto 74 21 11800","goto 78 26 7400"]
SMITH=["goto 74 37 22000","goto 74 1 17900","untilmap M255 26600","wait 1910",CHECK,
       "goto 88.8 32 12500","goto 88.8 19 12500","goto 81 20 9400","shot @name_smith",*action(81,22,4640)]
AGAIN=["goto 54 35 12800","goto 54 34 4900",*action(52,34,4170)]
FREEZE=["clockspeed 0"]
def verify(case,rows,log):
    assert all(len(r)==16 for r in rows),rows
    phases={"invite":"0001","truth":"12","pages":"233","garden":"3333","wait":"34",
            "uncover":"400","town":"0000","uncle":"01233","weak":"01233","before":"33",
            "due":"40","late":"40","legacy":"00","paid":"40","joined":"0","away":"4440",
            "postpone":"1123","return":"22234","tomorrow":"33","boundary":"340","dusk":"2233"}
    assert "".join(r[1] for r in rows)==phases[case],(case,rows)
    route={"garden":"M511 M563 M560 M560","town":"M560 M510 M255 M255",
           "return":"M511 M563 M511 M511 M511","away":"M560 M510 M560 M560"}
    if case in route: assert [r[0] for r in rows]==route[case].split(),rows
    read=lambda suffix:re.findall(r"\[DEBATE-"+suffix+r"\] (.*)",log)
    team=read("TEAM")
    party={"uncle":"-P132-P103-P130","late":"-P132-P103","joined":"-P103-P129"}
    assert len(team)==len(rows) and len(set(team))==1 and team[0].split()[0]==party.get(case,"-P103"),team
    assert all(r[14]==("7" if case in ("uncle","late") else "0") for r in rows)
    hall,yard,journal=map(lambda k:iter(read(k)),("HALL","YARD","JOURNAL"))
    books=0
    for i,r in enumerate(rows):
        mid,step,honor,book,known,told,smith,obj,goal,x,z,px,pz,h,hire,due=r
        n,now,morning=int(step),float(h),int(due)
        assert honor=="3"
        assert told==str(int(not n and (case in ("town","legacy","joined") or i>0 and case!="invite"))),r
        assert known==str(int(n>=2 or told=="1")),r
        assert smith==str(int(case=="town" and i==3)),r
        # The chain begins before the debate. Other probes may start from
        # simulated old flags without a book in their inventory.
        if n==3 and case in ("pages","uncle","weak","postpone","return","dusk"): books=1
        if case in ("garden","wait","uncover","town"): books=1
        assert int(book)==books,r
        text=next(journal)
        if n in (1,2,3,4):
            assert int(obj)==385+n,r
            if n==3:
                assert morning>now and morning%24==8,r
                days=morning//24-int(now//24)
                when={2:"in two mornings",1:"tomorrow",0:"today"}[days]
                assert "courtyard garden from 8 am "+when in text,(r,text)
            elif n==4:
                assert morning<=now and "sword" in text and "courtyard garden" in text,(r,text)
            else:
                assert "8 am to 6 pm" in text,text
        elif smith=="1":
            assert obj=="47" and "South Dojo" in text,(r,text)
            assert (goal,float(x),float(z))==("M513",38.,22.),r
        elif told=="1":
            assert obj=="49" and "swordsmith" in text,(r,text)
        else:
            assert obj=="51",r
        if n not in (3,4): assert morning==0,r
        if smith=="0":
            target=("M255",40.5,11.) if told=="1" else tuple(list(story.markers())[n][:3])
            assert (goal,float(x),float(z))==target,r
        if mid=="M511":
            cast="1 1 1" if n in (1,2) else "0 0 0"
            assert next(hall)==cast+(" 0 1" if known=="1" else " 1 0"),r
        if mid=="M560":
            actors=next(yard)
            armed=n==3
            if float(pz)>25:
                # Far side of the courtyard, outside the actor draw radius.
                assert actors.startswith("1 0 " if armed else "0 1 "),actors
            elif case=="joined":
                assert actors=="0 0 0 0 0 0 42.00 14.00",actors
            else:
                assert actors==("1 0 1 0 1 0" if armed else "0 1 0 1 0 0")+" 42.00 14.00",actors

    beats=[s.split()[0] for s in read("BEAT")]
    lead=case not in ("uncle","late")
    assert all(int(s.split()[2])==lead for s in read("BEAT")),beats
    if case in ("truth","uncle","weak","postpone"):
        reply={"truth":"path","uncle":"uncle"}.get(case,"weak")
        assert all(name in beats for name in ("matsu",reply,"answer","ask","name")),beats
        assert ("The Matsu speaker smiles. Weak." in log)==(reply=="weak")
        assert ("Akodo Shizue: ...And yet." in log)==(reply=="weak")
        assert log.count("Akodo Toturi: Who is that?")==1
        assert log.count("Karo: Akodo Hiruto's niece")==1
    if case in ("pages","uncle","weak","postpone","return","dusk"):
        assert log.count("Got Akodo's Leadership.")==1
        frames={s.split()[0]:[float(v) for v in s.split()[1:]] for s in read("BOOK")}
        assert set(frames)=={"offer","prize","leadership"}
        feet={s.split()[0]:[float(v) for v in s.split()[2:]] for s in read("FLOOR")}
        for shot in frames:
            assert 5.<min(feet[shot])<5.12,(shot,feet)
        for label,offset in (("offer",3),("prize",3),("prize",6),("leadership",6)):
            f=frames[label]
            assert sum((f[i]-f[i+offset])**2 for i in range(3)) < (.085 if label=="prize" else .06)**2,frames
        first=next(r for r in rows if r[1]=="3")
        assert int(first[15])==(int(float(first[13])//24)+2)*24+8,first
    else: assert "Got Akodo's Leadership." not in log
    found=case in ("uncover","due","late","paid","away","boundary")
    assert log.count("Days later. Akodo Kafu no longer wears")==int(found)
    assert log.count("Akodo Kafu: Rewrapping. The hilt was worn.")==int(found)
    if found: assert beats[-3:]==["courtier","belt","leave"],beats
    if case=="uncover": assert log.count("My sword? Rewrapping.")==1
    if case in ("invite","postpone","dusk"):
        assert "Come back later." in log and "Wait for court at 8 am." in log
        assert abs(float(rows[0][13])-float(rows[1][13]))<.1
        assert 32<=float(rows[-1][13])<32.3
    if case in ("wait","return"):
        assert "wait" in beats and 80<=float(rows[-1][13])<80.2
    if case in ("garden","before","tomorrow"):
        assert "Come back later." in log and "steel" in beats
        when={"garden":"in two mornings","before":"today","tomorrow":"tomorrow"}[case]
        assert "MSG : Meet Kafu in the courtyard garden from 8 am "+when+"." in log
        assert abs(float(rows[0][13])-float(rows[-1][13]))<.2
    if case in ("before","due","boundary"):
        assert all(abs(float(r[13])-(55+59/60 if r[1]=="3" else 56))<.00001 for r in rows),rows
    if case=="late": assert 150.5<=float(rows[-1][13])<150.7
    if case=="legacy": assert "MSG : Today: the bushido debate" not in log
    if case=="town":
        assert log.count("MSG Swordsmith: Rewrapped? Kafu-sama's blade?")==1
        assert "MSG Swordsmith: It hasn't been here." in log

def engine(case):
    if case=="invite":
        return run(case,[*START,*HOST,*action(52,34,3690),*action(52,34,5630)],hour=21,choice="1,0,1,0,0",save=case)
    if case=="truth":
        return reload_game("invite",case,[*SPEAK],choice="0",save=case)
    if case=="pages":
        return reload_game("truth",case,[*GIFT,*AGAIN],choice="1",save=case)
    if case=="garden":
        return reload_game("pages",case,[*EXIT,*SOUTH,*TEA],choice="1",save=case)
    if case=="wait":
        return reload_game("garden",case,[*TEA,"shot @name_after"],mid="M560",choice="0",save=case)
    if case=="uncover":
        return reload_game("wait",case,[*CLUE,"goto 78 26 6100",*action(78,28,2400)],mid="M560",save=case)
    if case=="town":
        return reload_game("uncover",case,[*DOOR,*SMITH],mid="M560")
    if case in ("uncle","weak"):
        opts=dict(lead="P132",party="P103,P130",flags=BASE+",G293=7,G294=2") if case=="uncle" else {}
        return run(case,[*START,*HOST,*SPEAK,*GIFT,*AGAIN],hour=13,
                   choice="0,1,1" if case=="uncle" else "0,2,1",**opts)
    if case=="before":
        return run(case,[*START,*TEA,"shot @name_armed"],78,26,"M560",AWAIT,choice="1",hour=55+59/60,extra=FREEZE)
    if case=="due":
        return run(case,[*START,*CLUE,"shot @name_spoken"],78,26,"M560",AWAIT,hour=56,extra=FREEZE)
    if case=="late":
        return run(case,[*START,*CLUE],78,26,"M560",AWAIT+",G293=7,G294=2",hour=150.5,lead="P132",party="P103")
    if case=="legacy":
        return run(case,[*START,*HOST],flags=BASE+",G499,G498,G1227=49",choice="1")
    if case=="paid":
        return run(case,[*START,*CLUE],78,26,"M560",BASE+",G499")
    if case=="joined":
        return run(case,[*START,"shot @name_garden"],78,26,"M560",BASE+",G499,G498,G1349,G1227=49",party="P129")
    if case=="away":
        return run(case,[*START,*DOOR,*HOME,*CLUE],76,26,"M560",AWAIT,hour=87.1)
    if case=="postpone":
        return run(case,[*START,*action(48,44,3730),*action(48,44,13300),*GIFT],48,42,
                   flags=BASE+",G1796=1,G1227=386",hour=20,choice="1,0,2")
    if case=="return":
        return reload_game("truth",case,[*EXIT,"goto 74 39 8900","untilmap M511 26100",
                         "wait 1950",CHECK,"goto 56 34 13700",*GIFT,*AGAIN],choice="0")
    if case=="tomorrow":
        return run(case,[*START,*TEA],78,26,"M560",AWAIT,hour=44,choice="1")
    if case=="boundary":
        return run(case,[*START,"wait 2630",CHECK,*CLUE],78,26,"M560",AWAIT,hour=55+59/60,extra=FREEZE)
    if case=="dusk":
        return run(case,[*START,*action(50,54,3410),*action(50,54,7880),*AGAIN],50,52,
                   flags=BASE+",G499,G1796=2,G1227=387",hour=18,choice="1,0,1",extra=FREEZE)
    raise KeyError(case)
def commands(data):
    if isinstance(data,dict):
        if "cmd" in data: yield data
        for child in data.values(): yield from commands(child)
    elif isinstance(data,list):
        for child in data: yield from commands(child)


class Debate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={mid:data[mid] for mid in ("M511","M560")}
        cls.gvars=json.loads((PROJECT/"data/gvar.json").read_bytes())
        cls.hall=cls.maps["M511"]["event"]
        cls.yard=cls.maps["M560"]["event"]
        cls.invite=cls.hall["#11#"]["page"][3]
        cls.floor=cls.hall["#117#"]["page"][1]
        cls.dais=cls.hall["#118#"]["page"][1]
        cls.armed=cls.yard["#10#"]["page"][0]
        cls.bare=cls.yard["#11#"]["page"][1]

    def test_smith_camp(self):
        import road_blocks as roads
        world=json.loads(roads.MAP.read_bytes())
        town=world["M255"]
        ground=json.loads(roads.GROUND.read_bytes())["M255"]
        index=json.loads((roads.OUT.parent/"index.json").read_bytes())
        generated,guards=roads.build("M255",town,ground,index,world)
        self.assertEqual(generated,json.loads(roads.OUT.read_bytes())["M255"])
        self.assertFalse([row for row in roads.CUT if row[0]=="M255"])
        placed=[dict(e,name=None) for e in town["event"].values() if e.get("memo")=="barricade"]
        self.assertCountEqual(placed,guards)
        camp=next(row for row in generated if row["flag"]=="G537")
        self.assertIn(["rb_camp_tent_b",39.25,2.,6.75],[t[:4] for t in camp["models"]])
        self.assertIn([76,11,5,5],camp["cells"])
        self.assertNotIn([78,12,5,5],camp["cells"])

    def test_regeneration(self):
        import stage_quests,gen_maps
        data,g=deepcopy(self.maps),deepcopy(self.gvars)
        story.apply(data,g)
        story.apply(data,g)
        self.assertEqual(data,self.maps)
        self.assertEqual(g,self.gvars)
        for key in (story.STEP,story.DUE):
            with self.assertRaises(ValueError): story.apply(data,{key:{}})
        for mid,entries in (("M511",story.HALL),("M560",story.YARD)):
            old=data[mid]["event"]
            _,fresh=gen_maps.make(mid)
            stage_quests.retain_coast(mid,fresh.ev,data[mid])
            rebuilt={**data,mid:{"event":fresh.ev}}
            story.apply(rebuilt,g)
            for n in {11,*entries}:
                k=f"#{n}#"
                self.assertEqual(fresh.ev[k],old[k])
            for n,(model,pos) in entries.items():
                k=f"#{n}#"
                self.assertEqual((old[k]["mdlid"],old[k]["pos"]),(model,pos))
                broken=deepcopy(data)
                broken[mid]["event"][k]["pos"][0]+=1
                with self.assertRaises(ValueError): story.apply(broken,g)
                with self.assertRaises(ValueError): story.retain(mid,{k:{}},data[mid])

    def test_choices(self):
        self.assertEqual(self.invite["reqs"],story.ACTIVE)
        invite=list(commands(self.invite))
        begin=next(x for x in invite if x.get("text0")=="Begin.")
        self.assertEqual(begin["text1"],"Not yet.")
        self.assertEqual(begin["cmdblocks"][1],[])
        self.assertTrue(next(x for x in invite if x.get("text")=="Today: the bushido debate.")["rtKeepClock"])
        self.assertEqual(self.floor["reqs"],story.ACTIVE+[story.flag(story.STEP,1),story.flag("G499",False)])
        self.assertEqual(self.dais["reqs"],story.ACTIVE+[story.flag(story.STEP,2),story.flag("G499")])
        for block in [self.invite,self.floor,self.dais]:
            wait=next(x for x in commands(block) if x.get("text0")=="Wait for court at 8 am.")
            self.assertFalse(wait["cmdblocks"][1])
        floor=list(commands(self.floor))
        choice=next(c for c in floor if "text2" in c)
        self.assertEqual([choice[f"text{i}"] for i in range(3)],[
            '"Whose honor was it at Sorrow\'s Path, when both armies called themselves righteous?"',
            '"My uncle told me to find the truth, even a Lion\'s truth."',
            '"Honor is following orders well."'])
        for path,key in zip(choice["cmdblocks"],("question","uncle","weak")):
            self.assertEqual(path[:2],story.beat(key,1060))
        self.assertEqual([x.get("text") for x in choice["cmdblocks"][2][2:]],
                         ["The Matsu speaker smiles. Weak.","...And yet."])
        self.assertEqual([x["name"] for x in floor if x.get("name")],
                         ["Matsu Speaker","Akodo Shizue","Akodo Shizue","Akodo Toturi","Karo"])
        all_cmd=list(commands([self.invite,self.floor,self.dais,self.armed,self.bare]))
        self.assertFalse(any(c.get("lvar")=="G060" for c in all_cmd))
        self.assertEqual([c for c in all_cmd if c["cmd"]=="cmd_itemop"],
                         [dict(cmd="cmd_itemop",itemid="A130",LV=1,num=1,op=0)])
        for part,cmd in [(self.invite,story.obj(386)),(self.floor,story.setv("G499")),
                         (self.floor,story.obj(387)),(self.dais,story.obj(388)),
                         (self.bare,story.setv("G498"))]:
            self.assertIn(cmd,list(commands(part)))
            self.assertEqual(all_cmd.count(cmd),1)
        self.assertEqual([c["rvar"] for c in all_cmd if c.get("lvar")=="G1227"][-1],49)

    def test_morning(self):
        f=story.flag
        self.assertEqual(self.armed["reqs"],[f("G498",False),f(story.STEP,4,"!=")])
        self.assertEqual(self.bare["reqs"],story.ACTIVE+story.FREE+[f(story.STEP,4),f("G499")])
        self.assertEqual(self.yard["#11#"]["page"][0]["reqs"],[f("G498")]+story.FREE)
        self.assertIn("clock.day()+2",str(self.dais))
        for part in (self.armed,self.invite):
            wait=next(x for x in commands(part) if x.get("text0")=="Wait until the appointed morning.")
            self.assertFalse(wait["cmdblocks"][1])
            self.assertIn(story.obj(389),wait["cmdblocks"][0])
        clue=[c for c in commands(self.bare) if "text" in c]
        self.assertTrue(clue[0]["rtKeepClock"])
        self.assertEqual(clue[1]["text"],"Rewrapping. The hilt was worn.")
        data=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf-8")
        for row in story.markers(): self.assertEqual(data.count(json.dumps(row)),1)
        self.assertEqual(data.count('"G1796"'),5)


if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(case)
    elif sys.argv[1:2]==["--verify"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(case)
    else: unittest.main()
