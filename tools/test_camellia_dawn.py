"""Dawn at the red torii. Run --engine all in order.

shore return delay reading cliff report east jetty bless leave clear crew altar south priest swap through night late spare strike stone join yet legacy finished
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import camellia_dawn as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def read_result(case):
    log=(OUT/("camellia_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[DAWN\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE="G630,G651,G660,G662,G664,G671,G672,G673,G683,G694,G695,G696,G697=2,G704,G705,G1227=84"
def run(case, steps, x=80, z=16, start="M297", flags=BASE, save=None,
        extra=(), choice="0,1", party="", hour=5.55, lead="P104", lv="43"):
    import playbot
    name = "camellia_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("camellia_" + uuid.uuid4().hex + ".bin")
    args = ["camelliatrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"camelliasave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=355)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[DAWN-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M297", choice="1", extras=()):

    import playbot
    payload = (OUT / ("camellia_" + seed) / "state.bin").read_bytes()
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

SPEAK=["wait 2880",CHECK,"goto 82 16 10600","talkto 82 14","until G1857 24500","untilmap M297 20000","wait 920",CHECK,"shot @name_west"]
READ=["until G1859 25100","untilmap M297 19000",*SPEAK]
WATCH=["goto 86 16 8500","talkto 86 14","wait 2370","untilmap M297 53000","wait 970",CHECK,"shot @name_sea"]
REPORT=["goto 87 17 8100","talkto 87 19","wait 1320","untilmap M297 20000","wait 920",CHECK,"shot @name_road"]
WALK=["goto 82 17 13900","face 82 14","wait 430","hold z 118","wait 2270","untilmap M297 22000","wait 1130",CHECK,"shot @name_pier"]
def engine(case):
    if case=="shore":
        return run(case,READ[:4]+["shot @name_prompt"],party="P133",save=case)
    if case=="return":
        return reload_game("shore",case,["goto 79 18 9700","goto 77 22.5 10300","hold up 953",
            "untilmap M941 21000","wait 1720",CHECK,"goto 16 9.5 8900","hold down 1050",
            "untilmap M297 24500","wait 1850","hold down 920","goto 79 18 11200",*SPEAK],
            extras=["camelliaadvance 6.40"])
    if case=="delay":
        return reload_game("shore",case,SPEAK[2:4]+["wait 1830",CHECK,*SPEAK[2:]],
            choice="1,0",extras=["camelliaadvance 7.45"])
    if case in {"strike","stone","join","yet"}:
        # Begin after the battle at the red torii, before either reply.
        branches={"strike":"0,0","stone":"0,1","join":"1,1","yet":"1,0"}
        flags=BASE.replace(",G696,G697=2","").replace(",G705","")
        return run(case,["wait 1010","face 56 25","wait 430",CHECK,"hold z 118","until G696 55000",*READ],
                   53,25,"M302",flags,party="P133",choice=branches[case],hour=23.6)
    if case=="legacy":
        return run(case,["until G1924 15000","wait 2700",CHECK,"goto 80 16 7000",
                         "wait 850",CHECK],flags=BASE+",G701,G698,G1230",extra=["item I177x1"])
    if case=="finished":
        return run(case,["wait 3300",CHECK,"goto 80 16 6800","wait 700",CHECK],
                   flags=BASE+",G701,G698,G1230,G1924,G1920,G1925,G1731,G1227=246",extra=["item I177x1"])
    if case in ("bless","leave"):
        offer=["goto 106.5 12.5 9300","face 109 12.5","wait 400","hold z 46","wait 2080",
               "untilmap M297 19600","wait 1070",CHECK,"shot @name_spirit"]
        if case=="bless":
            offer+=["goto 108 8 8100","face 110 8","wait 470","hold z 105",
                    "wait 1400","untilmap M297 19700","wait 950",CHECK]
        return reload_game("east",case,[*offer,"goto 105.65 9.34 8200","face 106 8","wait 370",
             "hold z 115","until G1920 23000","untilmap M297","wait 870",CHECK],choice="0" if case=="bless" else "1")
    if case=="south":
        return run(case,["wait 1460","warp M297 94 19","wait 1140","face 94 22","wait 400",CHECK,
                       "shot @name_aim","hold z 110","until G1925 15000","untilmap M297","wait 910",CHECK],
                   96,18,flags=BASE+",G701,G1924,G1920,G1227=259",extra=["item I177x1"],hour=6.12)
    if case in ("priest","swap"):
        hire=",G293=7,G294=2" if case=="swap" else ""
        return run(case,["wait 2480",CHECK,"shot @name_rack","face 98 24","wait 430","hold z 96",
                       "wait 1150","untilmap M297","wait 1230",CHECK,"shot @name_follows",
                       "warp M297 94 19","wait 1140","face 94 22","wait 400","hold z 110",
                       "until G1925 15000","untilmap M297","wait 910",CHECK,
                       "warp M297 98 21","wait 1660",CHECK,"shot @name_clear"],
                   98,21,flags=BASE+",G701,G1924,G1920,G1227=259"+hire,extra=["item I177x1","money 2200"],
                   choice="0",hour=6.12)
    if case=="altar":
        prayer=["face 93 25","wait 380","hold z 94","wait 1150","untilmap M297","wait 880",CHECK]
        priest=["goto 98 19 9700","goto 98 21.25 7900","face 98 24","wait 420","hold z 55","wait 1150","untilmap M297","wait 890",CHECK]
        return run(case,["wait 2460",CHECK,"shot @name_front",*prayer,"goto 92 19 7900",*priest,
                   "warp M297 94 19","wait 1140","talkto 94 22","until G1925 18000","untilmap M297","wait 950",CHECK,
                   *priest,"goto 94 19 7900","goto 94.4 22.9 8100",*prayer,"shot @name_shrine"],
                   92,22.7,flags=BASE+",G701,G1924,G1920,G1227=259",extra=["item I177x1"],
                   choice="1,1,1,0",hour=6.12)
    if case=="crew":
        # Approach from a pace back with another leader and two followers.
        # The sailor should not take either the approach or the Check.
        return run(case,["wait 2610","face 106 8","wait 430",CHECK,"goto 105.8 9.55 6200",
                       "face 106 8","wait 410",CHECK,"hold z 115","until G1920 22200",
                       "untilmap M297","wait 960",CHECK,"shot @name_done"],105.8,11.82,
                   flags=BASE+",G701,G1924,G1227=255,G293=7,G294=2",extra=["item I177x1"],
                   lead="P132",party="P104,P131",hour=6.12)
    if case=="clear":
        return run(case,["wait 2700",CHECK,"goto 106 6 6200","talkto 106 8","until G1920 21000",
                       "untilmap M297","wait 870",CHECK,"shot @name_done"],106,5.5,
                   flags=BASE+",G701,G699,G700,G1924,G1227=255",extra=["item I177x1,A139x1"],hour=6.12)
    if case=="jetty":
        return reload_game("east",case,["face 106 8","wait 350","hold z 116","until G1920 21000","untilmap M297 25000",
               "wait 980",CHECK,"goto 106 15 10000","goto 80 17 19000","wait 1260",CHECK,"shot @name_back"])
    if case=="night":
        # Walk into the neighbouring building. Reload inside it with the
        # lantern still to visit. Advance the clock to just before dawn.
        return reload_game("reading",case,["goto 79 18 9700","goto 77 22.5 10300","hold up 953",
                           "untilmap M941 21000","wait 1680",CHECK,"shot @name_away"],save=case)
    if case=="late":
        return reload_game("night",case,["goto 16 9.5 8900","hold down 1050","untilmap M297 24500","wait 1980",CHECK,"shot @name_return",
                  "hold down 920","goto 79 18 11200","goto 85 18 10200",*WATCH,*WATCH],mid="M941",choice="1,0",extras=["camelliaadvance 28.25"])
    if case=="spare":
        return reload_game("report",case,WALK+WALK,choice="1,0",extras=["camelliaadvance 35.75"])
    if case=="reading": return run(case, READ,party="P133",save=case)
    if case=="cliff": return reload_game("reading",case,WATCH,save=case)
    if case=="report": return reload_game("cliff",case,REPORT,save=case)
    if case=="east": return reload_game("report",case,WALK,save=case)
    if case=="through": return run(case,READ+WATCH+REPORT+WALK,party="P104,P133,P131",lead="P132",flags=BASE+",G293=7,G294=2")
    raise KeyError(case)

def verify(case,rows,log):
    choice=case in {"strike","join","yet","stone"}
    if choice:
        assert rows[0][0]=="M302"
        rows=rows[1:]
    objectives={
        "shore":[397],"return":[397,397,397,394],"delay":[397,397,394],
        "reading":[397,394],"cliff":[394,395],"report":[395,396],"east":[396,255],
        "bless":[255,255,255,259],"leave":[255,255,259],"jetty":[255,259,259],"clear":[255,259],"crew":[255,255,259],"altar":[259,259,259,256,256,256],"priest":[259,259,256,256],"swap":[259,259,256,256],"south":[259,256],"night":[394,394],"late":[394,394,394,395],
        "spare":[396,396,255],"through":[397,394,395,396,255],
        "strike":[397,394],"join":[397,394],"yet":[397,394],"stone":[397,394],"legacy":[255,255],"finished":[246,246],
    }
    assert [int(r[7]) for r in rows]==objectives[case],(case,rows)
    reloads={"return","delay","bless","leave","cliff","report","east","jetty","night","late","spare"}
    if case in reloads: assert "LOADSAVE done on " in log,case
    journal=re.findall(r"\[DAWN-JOURNAL\] (.*)",log)
    teams=re.findall(r"\[DAWN-TEAM\] (\S+)",log)
    if choice: teams=teams[1:]; journal=journal[1:]
    for i,row in enumerate(rows):
        mid,n,done,catch,legacy,answer,inv,obj,to,x,z,px,pz,h,hire,cast=row
        o=int(obj)
        assert int(n)=={394:1,395:3,396:4}.get(o,0),row
        assert done==catch==str(int(o in (255,259,256,246))),row
        assert legacy==str(int(case in ("legacy","finished"))),row
        assert int(answer)==(1 if case in ("strike","yet") else 2),row
        assert inv==str(int(o!=397)),row
        if o!=246:
            place={397:(41,7),394:(43,7),395:(43.5,9.5),396:(41,7),255:(53,4),259:(47,11),256:(45,10.5)}
            assert to=="M297" and (float(x),float(z))==place[o],row
            if mid=="M297":
                assert cast=={255:"-010",259:"-000",256:"-000",395:"-101"}.get(o,"-100"),row
            if 394<=o<=397: assert journal[i]==story.OBJECTIVES[o-394],(row,journal[i])
        else:
            assert cast=="-000",row
        expected=["P104"]
        if o in (397,394): expected.append("P133")
        if case in ("through","crew"):
            assert int(hire)==7
            expected=["P132",*expected,"P131"]
        assert teams[i]=="-"+"-".join(expected),(case,teams)
    read=case in ("reading","through","return","delay") or choice
    watch=case in ("cliff","through","late")
    report=case in ("report","through")
    walk=case in ("east","spare","through")
    for line,occurs in (("Got \"Against the Bloodspeakers\"",read),("About camellias.",read),
                        ("At the red torii, as the sun rises",watch),('\"Howl\" - complete.',watch),
                        ("My report will say",report),("Later. The harbour wall",walk)):
        assert log.count(line)==int(occurs),(case,line,log.count(line))
    if choice:
        assert "Someone who doesn't forgive you. Yet." in log if case in ("strike","yet") else "I took your stone." in log
        assert 30.<=float(rows[-1][13])<30.5,rows
    elif case=="delay":
        assert 7.45<=float(rows[1][13])<7.6 and 30.<=float(rows[-1][13])<30.25,rows
    elif case=="return":
        assert rows[1][0]=="M941" and 6.4<=float(rows[-1][13])<6.79,rows
    elif case in ("late","spare"):
        lower,upper=(28.,30.) if case=="late" else (35.,42.)
        assert lower<=float(rows[-2][13])<lower+1.,rows
        assert upper<=float(rows[-1][13])<upper+.5,rows
    elif case not in ("legacy","finished"):
        assert 6.<=float(rows[-1][13])<6.5,rows
    captures={a[0]:a for a in (line.split() for line in re.findall(r"\[DAWN-BEAT\] (.*)",log))}
    if read:
        for item in ("give1130","petal920","turn690"):
            assert captures[item][5:7]==["1","1"],item
            assert captures[item][2]==str(int(case!="through")),item
        hands=[v.split() for v in re.findall(r"\[DAWN-HAND\] (.*)",log)]
        assert [v[0] for v in hands]==["handF","handN"],hands
        assert float(hands[0][3])*float(hands[1][3])<0.
        for name,x,y,z in hands:
            # Each wrist supports one half under the open binding.
            assert abs(float(x))<=.14 and -.056<=float(y)<=-.022 and .05<=abs(float(z))<=.219,hands
    if watch:
        for item,count in (("wolves3920","2"),("wolves6610","1"),("wolves8400","1")):
            assert captures[item][3:5]==[count,"1"],captures
        assert "look1170" in captures
    if report: assert captures["report1210"][7]=="1"
    if walk:
        for point in ("east1860","north1110","end371"):
            x,z,hx,hz=map(float,captures[point][-4:])
            assert .57<((x-hx)**2+(z-hz)**2)**.5<1.39,(point,x,z,hx,hz)
        assert (x,z)==(53.,4.) and hz>4.6
    if case in ("through","east"):
        assert re.findall(r"\[DAWN-CHECK\] (.*)",log)[-1]=="*custom-137"
        assert all(v=="49.00 2.00 12.00" for v in re.findall(r"\[DAWN-RACK\] (.*)",log))
    if case in ("bless","leave"):
        history=re.findall(r"\[DAWN-SAILOR\] (.*)",log)
        assert history[0]=="0 0 0 1",history
        prize="1 1 1 0" if case=="bless" else "0 0 0 1"
        expected=["1 0 0 0",prize,prize] if case=="bless" else [prize,prize]
        assert history[1:]==expected,history
        assert log.count("Got an Orochi Scale.")==int(case=="bless")
        assert log.count("MSG : The jetty, slick")==1
        assert log.count("MSG Isawa Mieko: I remember their faces now.")==1
    if case in ("altar","priest","swap","south"):
        stations=re.findall(r"\[DAWN-RACK\] (.*)",log)
        assert stations==["49.00 2.00 12.00"]*(1 if case in ("priest","swap") else len(rows)),stations
        assert log.count("MSG Isawa Mieko: To the door. Not in.")==1
    if case=="south":
        assert "[DAWN-CHECK] *custom-140" in log
        assert not any(s in log for s in ("MSG Sea-shrine Priestess:","The sea shrine. The storm","CHOICE "))
    if case in ("priest","swap"):
        assert log.count("MSG : Your current hireling heads home.")==int(case=="swap")
        assert log.count("MSG Sea-shrine Priestess: The storm has a voice")==1
        statuses=re.findall(r"\[DAWN-ALTAR\] (.*)",log)
        before="1 1 0 7 2 2200" if case=="swap" else "1 1 0 0 0 2200"
        assert statuses==[before,"1 0 1 36 3 800","0 0 1 36 3 800","0 0 1 36 3 800"],statuses
    if case=="altar":
        assert log.count("MSG : The sea shrine. The storm")==2
        assert log.count("MSG Sea-shrine Priestess: The storm has a voice")==2
        assert log.count("Haruki kneels.")==1 and log.count("The water stays clear.")==1
        assert all(r[14]=="0" for r in rows)
    if case=="night": assert rows[-1][0]=="M941"
    if case=="crew": assert "[DAWN-CHECK] *custom-15" not in log
    if case in ("jetty","clear","crew"):
        assert "MSG : The jetty," not in log and "Got an Orochi Scale." not in log
        states=re.findall(r"\[DAWN-SAILOR\] (.*)",log)
        assert states==(["1 1 1 0"]*2 if case=="clear" else ["0 0 0 1"]*len(rows)),states
        assert log.count("MSG Isawa Mieko: I remember their faces now.")==1
        if case=="jetty": assert float(rows[-1][11])<41.


def commands(value):
    if isinstance(value,dict):
        if "cmd" in value: yield value
        for child in value.values(): yield from commands(child)
    elif isinstance(value,list):
        for child in value: yield from commands(child)


class Dawn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={k:raw[k] for k in ("M297","M302","M940","M653")}
        cls.town=raw["M297"]["event"]
        cls.cliff=raw["M302"]["event"]
        cls.vars=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_open_book(self):
        from borders.world import smdl
        import numpy as np
        # Check the exported vertices. Rounding both materials to the same
        # plane can leave a perfectly legible source model blank in the game.
        ch, groups = smdl((PROJECT / "resource/native_environment/camellia_book.mdl").read_bytes())
        y = ch[0][:, 1]
        rgb = ch[2][:, :3] * 255
        paper = y[rgb[:, 1] > 220]
        ink = y[rgb[:, 0] < 40]
        petal = y[(rgb[:, 0] > 150) & (rgb[:, 1] < 100)]
        self.assertLess(paper.max(), ink.min())
        self.assertLess(ink.max(), petal.min())
        faces = ch[0][groups[0]]
        edge = np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0])
        self.assertTrue(np.all(np.linalg.norm(edge, axis=1) > 0.))
        letters = np.all(faces[:, :, 1] == ink.min(), axis=1) & (edge[:, 1] > 0)
        self.assertGreater(int(letters.sum()), 100)

    def test_partial_rebuild(self):
        import gen_maps,stage_quests,phoenix_rendezvous
        for mid,keys in (("M297",(17,136,137,138,139,140,141,142,143)),("M302",(78,))):
            tmp=deepcopy(self.maps)
            fresh=gen_maps.make(mid)[1].ev
            stage_quests.retain_coast(mid,fresh,self.maps[mid])
            tmp[mid]["event"]=fresh
            phoenix_rendezvous.apply(tmp,self.vars)
            story.apply(tmp,self.vars)
            story.apply(tmp,self.vars)
            for n in keys:
                self.assertEqual(fresh[f"#{n}#"],self.maps[mid]["event"][f"#{n}#"])
            if mid=="M297":
                self.assertEqual(fresh["#18#"]["pos"],[98,4,24,2])
                for k in ("#7#","#15#"):
                    self.assertEqual(fresh[k]["mdl"]["r"],self.town[k]["mdl"]["r"])
            with self.assertRaises(ValueError):
                story.retain(mid,fresh,self.maps[mid])
        tmp=deepcopy(self.maps)
        flags=deepcopy(self.vars)
        story.apply(tmp,flags)
        self.assertEqual(tmp,self.maps)
        self.assertEqual(flags,self.vars)
        del tmp["M302"]["event"]["#78#"]
        story.apply(tmp,flags)
        self.assertEqual(tmp,self.maps)
        with self.assertRaises(ValueError): story.apply(tmp,{story.STEP:{"defval":False}})

    def test_performances(self):
        from pack_voices import key
        page=self.town["#17#"]["page"][1]
        self.assertEqual(page["reqs"],story.OPEN+[story.flag(story.STEP,0),story.flag(story.ARRIVED)])
        self.assertEqual(page["cmdblock"][0]["reqs"],page["reqs"])
        self.assertEqual(page["trigger"],2)
        self.assertEqual(self.town["#17#"]["reqs0"],[story.flag(story.STEP,0)])
        self.assertEqual(self.town["#17#"]["pos"],self.town["#136#"]["pos"])
        self.assertEqual(self.town["#143#"]["page"][0]["cmdblock"][-2],story.obj(397))
        lines=[(key(c["name"],c["text"]),c.get("emo","neutral"),c.get("act"))
               for c in commands(page) if c.get("name")]
        self.assertEqual(lines,[
            ("-1167086985","neutral","rei"),("-1132220965","neutral",None),
            ("-2047528775","surprised","surprise"),("-1357926143","neutral",None),
            ("1664378466","neutral",None),("551438084","worried",None),("1395232044","neutral",None)])
        self.assertEqual(self.town["#142#"]["mdlid"],"EP585")
        self.assertEqual(self.town["#7#"]["mdl"]["r"],[0,1.,0,.70,1.,.40])
        self.assertEqual(self.town["#15#"]["mdl"]["r"],[0,1.,0,.16,1.,.60])
        self.assertEqual([key(c["name"],c["text"]) for c in commands(self.town["#142#"]) if c.get("name")],
                         ["309621922"])
        self.assertEqual([self.town[f"#{n}#"]["mdlid"] for n in (136,137,140)],["EP582"]*3)

    def test_shrine_layout(self):
        import exittour, gen_maps, hirelings
        m,e=gen_maps.make("M297")
        seen,blocked,h=exittour.reach_map(m,e)
        self.assertEqual(hirelings.BY_N[36]["spots"],[("M297",72,20)])
        fixed=self.town["#18#"]
        self.assertEqual(fixed["pos"],[98,4,24,2])
        self.assertEqual(e.ev["#18#"]["pos"],fixed["pos"])
        self.assertEqual(fixed["mdlid"],"EP486")
        self.assertIn(story.flag("G293",36,"!="),fixed["reqs0"])
        mobile=self.town["#55#"]
        self.assertEqual(mobile["mdlid"],fixed["mdlid"])
        self.assertEqual(mobile["reqs0"],[story.flag("G293",36)])
        self.assertEqual(mobile["moveaction"],"rt_follow")
        for k in ("#11#","#140#"):
            x,_,z,_=self.town[k]["pos"]
            self.assertGreaterEqual((x-98)**2+(z-24)**2,13)
        for x,z in ((98,24),(98,23),(98,22),(98,21),(98,20),(94,19),(94,20),(94,21),(92,23)):
            self.assertTrue(seen[z,x] and not blocked[z,x] and h[z,x]==4,(x,z))

    def test_awards_and_recovery(self):
        f=story.flag
        for m,k,p in ((self.town,141,0),(self.town,142,0),(self.cliff,78,0),(self.town,136,1)):
            a=m[f"#{k}#"]
            page=a["page"][p]
            self.assertEqual(page["reqs"][:2],story.OPEN)
            if k!=136: self.assertEqual(page["reqs"],a["reqs0"])
        cliff=self.cliff["#78#"]["page"][0]
        self.assertEqual(cliff["trigger"],6)
        self.assertEqual(cliff["reqs"][-1],f(story.STEP,2))
        self.assertEqual(cliff["cmdblock"][-1],story.go("M297",43.,8.))
        look=self.town["#141#"]
        self.assertIn(story.go("M302",28.,9.5),list(commands(look)))
        for k in ("#141#","#136#"):
            wait=next(c for c in commands(self.town[k]) if c["cmd"]=="cmd_choices")
            self.assertEqual(wait["cmdblocks"][1],[])
            self.assertIn("waitForSceneHour",wait["cmdblocks"][0][0]["code"])
        found=[c for c in commands(self.maps) if c.get("itemid")=="I177"]
        self.assertEqual(len(found),1)
        self.assertEqual((found[0]["op"],found[0]["num"]),(0,1))
        self.assertIn(found[0],list(commands(self.town["#17#"]["page"][1])))
        self.assertEqual([c["op"] for c in commands(cliff) if c.get("playerid")=="P133"],[0])
        all_walk=list(commands(self.town["#136#"]))
        walk=[c["code"] for c in all_walk if "sceneWalk" in c.get("code","")]
        self.assertEqual(walk,["::Rokugan.sceneWalk( 136, 53.0, 7.0, 4.3);",
                               "::Rokugan.sceneWalk( 136, 53.0, 4.0, 1.4);"])
        self.assertEqual([c.get("lvar") for c in all_walk[-5:]],["G701",story.STEP,"G1924",None,"G1227"])
        self.assertEqual(all_walk[-1]["rvar"],255)
        legacy=self.town["#17#"]["page"][2]
        self.assertEqual(legacy["reqs"],[f("G701"),f("G1731",False),f("G1924",False)])
        self.assertEqual(legacy["trigger"],6)
        self.assertEqual(legacy["cmdblock"][-1]["rvar"],255)
        self.assertNotIn("I177",str(legacy))
        for n in (17,136,141,142):
            self.assertFalse(any(c.get("lvar")=="G698" for c in commands(self.town[f"#{n}#"])))

    def test_directions(self):
        plugin=PROJECT/"plugin/rokugan"
        marker=(plugin/"RokuganMarker.sk").read_text(encoding="utf8")
        self.assertIn(story.MARKER,marker)
        self.assertLess(marker.index("JOURNAL_QUESTS"),marker.index(story.MARKER))
        data=(plugin/"RokuganMarkerData.sk").read_text(encoding="utf8")
        for beat in story.markers(): self.assertIn(json.dumps(beat),data)
        self.assertNotIn('["M302", 43.0, 7.0,',data)
        self.assertEqual(tuple(json.loads((ROOT/"tools/_objectives.json").read_bytes())[393:397]),story.OBJECTIVES)
        for text in story.OBJECTIVES:
            self.assertIn(text,(plugin/"RokuganObjectives.sk").read_text(encoding="utf8"))

if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(case)
    elif sys.argv[1:2]==["--verify"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(case)
    else: unittest.main()
