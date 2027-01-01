"""Cakon through the crater shrine. --engine LABEL CASE... or --verify LABEL CASE..."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
SCHOOL={"open":1,"loss":2,"win":2,"guard":3,"reload":3}
DOCK="G1038 G1062 G1039 G1040 G1398 G1227"
SPARROW={"same":(2,65),"early":(2,0),"normal":(1,0),"practice":(2,0),"decline":(3,0)}
STORY="G1038,G1062,G1040,G1054,G1055,G1063,G1064,G1066,G1067"
ALL="G1234,G1235,G1236,G1237,G1238,G1239,G1240,G1241,G1801"
STUDY={"wolf":(1,4,7),"wind":(2,5,8),"bodyguard":(3,6,9)}
CHAPTER4=STORY+",G1075,G1078,G1094,G1097,G1113,G1115,G1116,G1132,G1134,G1138,G1142,G1143"


def walk(rows):
    for row in rows:
        yield row
        for branch in row.get("cmdblocks",[]):
            yield from walk(branch)


class Sayo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world=json.loads((PROJECT/"data/map.json").read_bytes())

    def event(self,m,n):
        return self.world[f"M{m:03}"]["event"][f"#{n}#"]

    def body(self,m,n,p=1):
        return self.event(m,n)["page"][p]["cmdblock"][0]["cmdblocks"][0]

    def test_riverbank_and_first_school(self):
        path=next(c for c in walk(self.body(99,9)) if 'P107' in c.get('text7',''))
        enter=path["cmdblocks"][7][0]["cmdblocks"][1]
        self.assertIn('pathBegin( "P107")',enter[0]["code"])
        self.assertEqual((enter[1]['lvar'],enter[1]['rvar'],enter[2]["dest"]["mapid"]),("G1038",True,"M414"))
        river=self.body(414,3)
        self.assertEqual([c['rvar'] for c in river if c.get('lvar')=='G1062'],[True,True])
        self.assertEqual(river[-1]["dest"]["mapid"],"M415")
        dock=self.body(415,2)
        school=next(c for c in walk(dock) if "Wind Technique" in c.get("text1",""))
        fights=lambda rows:[c['gid'] for c in walk(rows) if c['cmd']=="cmd_battle1"]
        for i,arm in enumerate(school['cmdblocks'],1):
            self.assertEqual([(c['lvar'],c['rvar']) for c in arm if c['cmd']=='cmd_compute'],[("G1039",i)])
            self.assertEqual(fights(arm),[177] if i==2 else [])
        self.assertEqual(fights(dock),[177,132])
        self.assertEqual([(c["itemid"],c["num"]) for c in dock if c["cmd"]=="cmd_itemop"],[("I418",2),("I421",2)])

    def test_study_menus_and_legacy_missing_second_pick(self):
        import gen_maps as gm
        player=json.loads((PROJECT/"data/player.json").read_bytes())["P107"]
        self.assertEqual([(r["LV"],r["skillid"]) for r in player["lvoption"] if r.get("skillid") in {"S728","S729","S730","S731"}],
                         [(15,"S728"),(30,"S729"),(45,"S730"),(60,"S731")])
        self.assertIn("15, 30, 45 and 60",gm.RONIN_RANKS)
        def menus(rows,variable):
            found={}
            start=next(i for i,c in enumerate(rows) if c.get("text","").startswith(gm.RONIN_RANKS))
            self.assertTrue(rows[start-1]["text"].startswith("Rank "))
            for test in rows[start+1:]:
                if test["cmd"]!="cmd_if":break
                key=tuple(q["rvar"] for q in test["reqs"])
                self.assertNotIn(key,found)
                self.assertEqual([q['lvar'] for q in test['reqs']],["G1039","G1092"][:len(key)])
                choices,=test["cmdblocks"][0]
                selected=[]
                for idx,arm in enumerate(choices["cmdblocks"]):
                    value,=arm
                    self.assertEqual(value["lvar"],variable)
                    selected.append(value["rvar"])
                    self.assertEqual(choices[f"text{idx}"],gm.RONIN_STUDIES[value["rvar"]])
                found[key]=tuple(selected)
            return found
        second={(1,):(4,2,3),(2,):(5,1,3),(3,):(6,1,2)}
        third={}
        for (a,),arms in second.items():
            for b in arms+(0,):
                held={a,b}-{0}
                third[a,b]=tuple(n for n in (7,8,9,4,5,6,1,2,3) if n not in held and
                                  (n<=3 or n-3 in held and (n<=6 or n-6 in held)))
        self.assertEqual(sum(len(choices) for (a,b),choices in third.items() if b),27)
        for m,flag,expected in [(424,"G1092",second),(437,"G1133",third)]:
            for rows in (self.body(m,3),gm.make(f"M{m}")[1].ev["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]):
                self.assertEqual(menus(rows,flag),expected)
        for rows in (self.body(443,6,0),gm.make("M443")[1].ev["#6#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]):
            ending=next(c["text"] for c in rows if 'Tiger in the Blood' in c.get("text",""))
            self.assertIn("Rank 4 at level 45 and Rank 5 at level 60",ending)
            self.assertIn("eta village outside Cakon",ending)
        self.assertEqual(self.event(418,500)['reqs0'],[gm.flag('G1801'),gm.flag('G1054')])

    def test_sparrow_requires_an_available_local_guide(self):
        from itertools import product
        npc=self.event(424,25)
        for school,hired,landed in product((1,2,3),(0,63,65),(False,True)):
            state=dict(G1039=school,G293=hired,G1066=landed)
            def holds(r):
                self.assertIn(r["op"],("==","!="))
                return (state[r["lvar"]]==r["rvar"])==(r["op"]=="==")
            page=next((i for i in (1,0) if all(holds(r) for r in npc["page"][i]["reqs"] or npc["reqs0"])),None)
            self.assertEqual(page,int(school==2) if landed and hired!=65 else None)
        hire=npc["page"][0]["cmdblock"][-1]
        self.assertEqual(npc["page"][1]["cmdblock"][-1],hire)
        practice,=[c for c in walk(npc["page"][1]["cmdblock"]) if "Practise for one touch" in c.get("text1","")]
        self.assertEqual(practice["cmdblocks"][0],[])
        self.assertEqual(practice["cmdblocks"][1][-1]["cmd"],"cmd_ret")
        self.assertFalse(any(c["cmd"]=="cmd_moneyop" for c in walk(practice['cmdblocks'][1])))

    def test_story_choices_have_distinct_consequences(self):
        def rows(m,n,p=0):
            return self.event(m,n)["page"][p]["cmdblock"]
        def outcomes(m,n,p,prompt):
            gate,=[c for c in walk(rows(m,n,p)) if c.get("text0","").startswith(prompt)]
            return [set(c["lvar"] for c in walk(arm) if c["cmd"]=="cmd_compute" and c["rvar"])
                    for arm in gate["cmdblocks"]]
        for page in (0,3):
            self.assertEqual(outcomes(417,7,page,"Shoo"),[{"G1044"},set()])
            self.assertEqual(sum(c.get("lvar")=="G1061" for c in walk(rows(417,7,page))),1)
        self.assertEqual(outcomes(420,7,0,"Return it"),[{"G1049","G060"},{"G1050","G060"}])
        self.assertEqual(outcomes(422,8,0,"Pilfer"),[{"G1065","G060"},set()])
        self.assertEqual(outcomes(424,7,0,"Spare them."),[{"G1069","G060"},{"G1070"}])
        self.assertEqual(outcomes(426,3,0,"Crawl"),[{"G1073"},set()])
        self.assertEqual(outcomes(428,10,0,'"I\'ll keep'),[{"G1076"},{"G1077"}])
        self.assertEqual(outcomes(436,6,0,"Tell the grandchildren"),[{"G1112"},set()])
        self.assertEqual(outcomes(430,5,1,"Tell him the truth"),[{"G1114"},set()])
        self.assertEqual(outcomes(438,13,0,"Remedy"),[{"G1136"},set()])
        self.assertEqual(outcomes(438,15,0,"Pay for the roof"),[{"G1137"},set()])
        teahouse=self.body(438,16,0)
        choice,=[c for c in teahouse if c["cmd"]=="cmd_choices"]
        self.assertIn("opens her mouth to accept",str(choice["cmdblocks"][0]))
        self.assertIn("cup down upside down",str(choice["cmdblocks"][1]))
        self.assertIn('G1076',str(teahouse[teahouse.index(choice)+1:]))
        self.assertEqual(self.event(439,5)["page"][1]["reqs"],
                         [dict(lvar="G1143",op="==",rvar=True),dict(lvar="G1154",op="==",rvar=False)])

    def test_separate_jar_and_monk_checks(self):
        import gen_maps as gm
        import cakon_monk as monk
        room=self.world["M417"]
        self.assertEqual(monk.CLEAR,self.event(417,114)["page"][1]["cmdblock"][-1])
        self.assertEqual(monk.CLEAR,self.event(417,7)["page"][0]["cmdblock"][-1])
        self.assertEqual(monk.CLEAR,self.event(417,7)["page"][2]["cmdblock"][-1])
        self.assertNotIn(monk.CLEAR,list(walk(self.event(417,7)["page"][3]["cmdblock"])))
        for old in (monk.original(room,"M417"),{"event":gm.make("M417")[1].ev}):
            before=json.dumps(old)
            monk.stage({"M417":old})
            once=json.dumps(old)
            monk.stage({"M417":old})
            self.assertEqual(once,json.dumps(old))
            self.assertEqual(before,json.dumps(monk.original(old,"M417")))

    def test_monk_survives_standalone_quest_rebuild(self):
        import gen_maps as gm
        import cakon_monk as monk
        import people_quests
        from copy import deepcopy
        for fresh in (False,True):
            data=deepcopy(self.world)
            if fresh:
                data["M417"]={"event":gm.make("M417")[1].ev}
                monk.stage(data)
            for _ in range(2):
                people_quests.apply(data,gm)
                for n in (7,114):
                    prior=deepcopy(self.event(417,n)["page"])
                    if fresh:
                        # The separate dialogue pass supplies Sayo's expressions.
                        for page in prior:
                            for row in walk(page["cmdblock"]):
                                row.pop("emo",None)
                    self.assertEqual(data["M417"]["event"][f"#{n}#"]["page"],prior)

    def test_both_routes_reach_the_lantern_and_the_crater(self):
        from itertools import product
        def script(seq,flags,fights):
            for c in seq:
                if c["cmd"]=="cmd_if":
                    self.assertTrue(all(i["op"]=="==" for i in c["reqs"]))
                    take=all(flags.get(i["lvar"],False)==i["rvar"] for i in c["reqs"])
                    if take or len(c["cmdblocks"])>1:
                        script(c["cmdblocks"][int(not take)],flags,fights)
                elif c["cmd"]=="cmd_compute":
                    flags[c["lvar"]]=c["rvar"]
                elif c["cmd"]=="cmd_battle1":
                    fights.append(c["gid"])
        menus=[c for c in walk(self.event(439,5)["page"][1]["cmdblock"]) if c["cmd"]=="cmd_choices"]
        self.assertEqual(len(menus),3)
        menu=menus[0]
        for variant in menus[1:]:
            self.assertEqual(variant["cmdblocks"],menu["cmdblocks"])
        for road,key,helped,cured in product((1,2),(False,True),(False,True),(False,True)):
            flags=dict(G1147=True,G1137=key,G1112=helped,G1136=cured)
            fights=[]
            script(menu["cmdblocks"][road-1],flags,fights)
            self.assertEqual(flags["G1144"],road)
            for ev in (5,6,7):
                script(self.event(442,ev)["page"][0]["cmdblock"],flags,fights)
            expected=([] if helped or key else [149]) if road==1 else [149,150]+([] if key else [151])
            self.assertEqual(fights,expected)
            self.assertTrue(flags["G1148"] and (road==1 or flags["G1150"]))
            for ev in (9,11):
                script(self.event(442,ev)["page"][0]["cmdblock"],flags,fights)
            self.assertTrue(flags["G1151"] and flags["G1152"])
            self.assertEqual(fights,expected+[153])
            ending=self.event(443,6)["page"][0]["cmdblock"]
            script(ending,flags,fights)
            self.assertTrue(flags["G1154"] and flags["G1158"])
            self.assertEqual(flags["G1227"],227)
            self.assertTrue(flags["G1230"])
            fallback=self.event(438,103)["page"][1]
            self.assertEqual(fallback["reqs"],[dict(lvar="G1230",op="==",rvar=False),dict(lvar="G1154",op="==",rvar=True)])
            script(fallback["cmdblock"],flags,fights)
            self.assertEqual(flags["G1227"],227)
            older={"G1154":True}
            script(fallback["cmdblock"],older,fights)
            self.assertEqual((older["G1227"],older["G1230"]),(211,True))
            self.assertEqual(self.event(438,102)["reqs0"],[dict(lvar="G1154",op="==",rvar=True)])


def engine(label,case):
    import playbot
    tag=f"ronin_{label}_{case}"
    assert re.fullmatch("[a-z0-9]+",label)
    args=[tag,"encinc 0","clockspeed 0","clock 11.5"]
    flags="G060=12,G1038,G1062"
    start=("M903",27,22)
    steps=["wait 3632",TRACE]
    choice,mini,lead,lv="1",None,"P107","15"
    slot=None
    snap=Path("tmp")/("ronin_"+uuid.uuid4().hex+".bin")
    if case in ("reload","resume"):
        source="guard" if case=="reload" else "next"
        raw=(OUT/f"ronin_{label}_{source}"/"state.bin").read_bytes()
        assert len(raw)>1024
        saves=Path(playbot.TOOL)/"savedata"
        slot=next(saves/f"save{n:03d}.bin" for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
        args+=["loadsave "+slot.stem[4:]]
        flags,lead="G000",""
    if case in SCHOOL:
        if case=="open":
            start=("M099",38,7)
            steps=["until G1062 79000"]
            choice,flags,lead,lv="0,7,0,1","G000","","1"
        elif case=="reload":
            steps=["untilmap M415 44000","wait 5400"]
        else:
            steps+=["warp M415 38 13"]
            if case=="guard":
                args+=["roninsave "+snap.as_posix()]
                choice="2,0"
            else:
                mini="win" if case=="win" else "lose"
                choice="1,1"
        steps+=["until G1039 43000","wait 1826","untilmap M415 116000","wait 1972","vars "+DOCK,TRACE]
        if case=="reload":
            steps+=["warp M903 27 22","wait 2409","warp M415 38 13","wait 3412","vars "+DOCK,TRACE]
    elif case in SPARROW:
        school,hired=SPARROW[case]
        flags=("G1038,G1062,G1040,G1055,G1067" if case=="early" else STORY)+f",G1039={school}"
        if hired:flags+=",G293=65,G294=4"
        mini="win" if case=="practice" else None
        if case=="practice":
            args+=["minihard"]
            lv,choice="28","1,1"
        elif case=="normal":
            args+=["money 1300"]
            flags+=",G1083,G1085,G1068,G1960,G1965"
            choice="0"
        steps+=["warp M424 92.4 13.1","wait 7410","hold up 274","wait 580","face 92 17","wait 565","pos",TRACE]
        if not hired and case!="early":
            steps+=["hold z 175","wait 2872","untilmap M424 67254","wait 893",TRACE]
        if case=="practice":
            steps+=["face 92 17","wait 743","hold z 153","wait 2888","untilmap M424 67254","wait 893",TRACE]
        steps+=["vars G1066 G293 G294"]
    elif case in ("search","day","returned"):
        flags=STORY+",G1039=1,G1083,G1085"
        if case=="search":flags+=",G1068,G1960,G1965"
        if case=="returned":flags+=",G1068,G1960,G1071,G1093"
        for x,z in ((42,25),(74,19)):
            steps+=[f"warp M424 {x+.25} {z-4}","wait 6833","hold up 234","wait 422",
                    f"face {x} {z}","wait 702","pos",TRACE,"hold z 152","wait 1287",
                    "untilmap M424 17524","wait 748",TRACE]
        steps+=["vars G1083 G1085 G1068 G1965"]
    elif case in ("dog","late","walk","accept","jar","both","hiro","before"):
        flags="G1038,G1062,G1039=1,G1040,G1041,G1042"
        if case in ("late","walk","both"):flags+=",G1054,G1055,G2574"
        if case=="accept":flags+=",G1054,G1055"
        if case in ("hiro","before"):flags+=",G1054,G1055,G1154"
        if case=="hiro":flags+=","+ALL
        choice="1" if case=="walk" else "0,0"
        mid,x,z=(418,69,21) if case in ("hiro","before") else (417,104,16)
        if case in ("jar","both"):
            # This spot is within reach of both residents. The prompt is the jar.
            steps+=["warp M417 104.23 12","wait 7350","hold up 239","wait 650","face 104 16","wait 610","pos",TRACE]
            for _ in range(2):
                steps+=["hold z 142","wait 1173","untilmap M417 23000","wait 847",TRACE,"vars G2462 G1061"]
            steps+=["hold up 565","wait 661"]
        elif mid==417:
            steps+=["warp M417 104.1 20","wait 7425","hold down 211","wait 561"]
        else:
            steps+=[f"warp M{mid} {x+.23} {z-4}","wait 7350","hold up 239","wait 650"]
        steps+=[f"face {x} {z}","wait 610","pos",TRACE]
        for _ in range(2):
            steps+=["hold z 142","wait 1173",f"untilmap M{mid} 23000","wait 847",TRACE]
        steps+=["vars G1044 G1061 G2574 G2575 G1802 G1227"]
    elif case in STUDY:
        school,second,third=STUDY[case]
        flags=STORY+f",G1075,G1094,G1097,G1113,G1039={school}"
        choice="0,0,0" if case!="bodyguard" else "0,1,0"
        lv="45"
        for mid,x,z,goal in ((424,85,12,"G1078"),(430,40,16,"G1116"),(437,32,19,"G1132")):
            steps += [f"warp M{mid} {x} {z}",f"until {goal} 39000",f"untilmap M{mid} 41000","wait 953",
                      "vars G1039 G1092 G1078 G1114 G1116 G1133 G1227",TRACE]
    elif case=="resume":
        choice="7,1"
        steps=["until G300 32042","wait 1130","vars G300 G1241 G1398",TRACE]
    elif case in ("promise","legend","inn","stay","next"):
        flags=CHAPTER4+",G1039=1,G1092=4,G1133=7,G1144=1,G1145,G1146,G1147,G1148,G1151,G1152"
        lv="45"
        if case in ("promise","legend"):
            flags+=",G1114" if case=="promise" else ""
            choice="2,2"
            steps+=["warp M443 33 19","wait 3286","hold right 1102","until G1154 24000",
                    "untilmap M438 37000","wait 8210",TRACE,"vars G1158 G1154 G1227 G1230"]
        elif case=="next":
            flags+=",G1154,G1158"
            choice="0,1"
            args+=["roninsave "+snap.as_posix()]
            steps+=["warp M438 34 19","wait 7840",TRACE,"vars G1227 G1230"]
        else:
            choice="1" if case=="inn" else "2,2"
            flags+=","+ALL+",G1154,G1158"
            steps+=["warp M438 34 19","wait 7840",TRACE]
        approach="goto 40 15 7300" if case=="legend" else "goto 39.5 18.6 4900"
        steps+=[approach,"wait 575","face 40 17","wait 645","pos",TRACE,"hold z 156","wait 2196",
                "until G300 32042" if case=="next" else "untilmap "+("M120" if case=="inn" else "M438")+" 24862",
                "wait 1592","vars G1177 G1241 G1398 G300",TRACE]
        if case in ("legend","stay"):
            steps+=["warp M903 27 22","wait 2125","warp M438 39.5 16.2","wait 5702",
                    "face 40 17","wait 560",TRACE,"hold z 154","wait 2300","untilmap M438 17525",TRACE]
    else:
        raise ValueError(case)
    steps+=["pos","shot "+tag+"_end","wait 423"]
    if slot:
        with slot.open("xb") as f:f.write(raw)
    try:
        _,late=playbot._launch(tag,*start,steps,lead=lead,lv=lv,vars_=flags,choice=choice,mini=mini,
                               extra=args,hidden=True,laptop=True,quiet=True,fast=True,secs=205)
        assert not late
        if case in ("guard","next"):
            path=Path(playbot.TOOL)/snap
            payload=path.read_bytes()
            assert len(payload)>1024
            (OUT/tag/"state.bin").write_bytes(payload)
            path.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()


def verify(label,case):
    tag=f"ronin_{label}_{case}"
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"NOT reached|NOT set|AN ERROR|ERROR EventRunner|EventRunner ERROR|BOT evalf .* threw|compile error|Exception in thread",log)
    if case in SCHOOL:
        for k,v in zip(DOCK.split(),("true","true",SCHOOL[case],"true",0,147)):
            assert f"BOT var {k} = {v}" in log,(k,v)
        assert "[RONIN] M415 V1 E0 PP107 " in log
        assert log.count("[RONIN] M415 V1 E0 PP107 herbs2 wine2")==(2 if case=="reload" else 1)
        assert log.count("BOT MAP M883")==int(case!="reload")+int(case in ("win","loss"))
        assert log.count("[IAI] resolved X177 ")==int(case in ("win","loss"))
        if case=="open":
            assert "road begins: P107" in log and "BOT MAP M414" in log
        if case=="loss":
            assert "Your point. Hold still" in log
        if case=="win":
            assert "By the handle. Mind the eggs." in log
        if case=="guard":
            assert "[RONIN-SAVED] M415 1147" in log
        if case=="reload":
            assert log.count("Resume scene 1147 on M415 after save")==1
            assert log.count("[RONIN] M415")==2
        assert log.count("Got Ginseng Root x2.")==int(case!="reload")
        assert log.count("Got Rice Wine x2.")==int(case!="reload")
    elif case in SPARROW:
        school,hired=SPARROW[case]
        expected=-1 if hired or case=="early" else int(school==2)
        assert f"[RONIN-NPC] M424 #25 P{expected} V{int(expected>=0)}" in log
        assert log.count("[IAI] resolved X180 ")==2*int(case=="practice")
        if case=="practice":
            assert log.count("X180 WIN actorP107")==2 and log.count("River Wind Kimono awarded")==1
            assert log.count("K1 R1")==2
        if case=="normal":
            hired=65
            assert "Z1300 K0 R0" in log and "Z400 K0 R0" in log
            assert "[RONIN-NPC] M424 #25 P-1 V0" in log
            assert "BOT var G294 = 3" in log
        if expected>=0:assert "Fox or Sparrow" in log and "D25" in log
        assert f"BOT var G293 = {hired}" in log
    elif case in ("search","day","returned"):
        for n,visible,line in ((8,case!="search","I sleep at midnight."),(19,case=="day","Ribbons... combs...")):
            assert f"[FLOWERS] #{n} P{1 if visible else -1} V{int(visible)}" in log
            assert (line in log)==visible and (f"D{n} " in log)==visible
    elif case in ("dog","late","walk","accept","jar","both"):
        assert "D7 " in log and "BOT var G1061 = true" in log
        calls=re.split(r"^\[RT\] BOT step \d+: hold,z,\d+",log,flags=re.M)[1:]
        if case in ("jar","both"):
            jar,empty,*calls=calls
            assert all("BOT var G2462 = true" in c and "BOT var G1061 = false" in c for c in (jar,empty))
            assert log.count("Got a Panacea.")==1 and "Nothing else in an old jar." in empty
            assert "D114 " in log and "MSG Beggar-monk:" not in jar+empty
        first,again=calls
        assert log.count("a stray dog snaps")==1
        assert ("a stray dog snaps" in again)==(case=="accept")
        assert ("BOT var G1044 = true" in log)==(case!="walk")
        reminder="Strong cedar. What else is strong?"
        assert reminder not in first and ((reminder in again)==(case!="accept"))
        if case in ("late","walk","accept","both"):
            assert "BOT var G2574 = true" in log and "BOT var G2575 = false" in log
            assert log.count("The fat crows are the guilty ones.")==(1 if case=="accept" else 2)
    elif case in ("hiro","before"):
        assert ("D500 " in log)==(case=="hiro")
        assert ("BOT var G1802 = true" in log)==(case=="hiro")
        if case=="hiro":
            assert "BOT var G1227 = 249" in log and log.count("The tiger is loud tonight.")==1
            assert log.count("I'll meet you at the old well")==1
    elif case in STUDY:
        school,second,third=STUDY[case]
        for var,value in [("G1039",school),("G1092",second),("G1133",third),("G1078","true"),("G1116","true"),
                          ("G1227",154),("G1227",160),("G1227",165)]:
            assert f"BOT var {var} = {value}" in log,(var,value)
        assert log.count("These studies shape Sayo's story.")==2
        assert ("BOT var G1114 = true" in log)==(case!="bodyguard")
    elif case in ("next","resume"):
        if case=="next":
            assert "[RONIN-SAVED] M438 6" in log and " BOT var G1227 = 211" in log
            assert "D102 " in log
        else:
            assert "A road-marker, new-carved" not in log and "Whose road next?" in log
        assert "road begins: P101" in log and "BOT MAP M200" in log
        assert "BOT var G300 = true" in log and "BOT var G1241 = true" in log and "BOT var G1398 = 0" in log
    elif case in ("promise","legend","inn","stay"):
        if case in ("promise","legend"):
            assert "BOT var G1154 = true" in log and "BOT var G1158 = true" in log
            assert "BOT var G1227 = 227" in log and "Rank 4 at level 45 and Rank 5 at level 60" in log
            assert ("For Old Mosuke" in log)==(case=="promise")
            assert "BOT var G1230 = true" in log and "the road-marker near here" not in log
        assert "BOT var G1241 = true" in log and "BOT var G1177 = true" in log
        assert "BOT var G1398 = 0" in log and "A road-marker, new-carved" in log and "D102 " in log
        assert ("BOT MAP M120" in log)==(case=="inn")
        assert log.count("A road-marker, new-carved")==(2 if case in ("legend","stay") else 1)
    print(tag,re.findall(r"^\[RONIN\] (.*)$",log,re.M),flush=True)


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            if sys.argv[1]=="--engine":engine(sys.argv[2],case)
            verify(sys.argv[2],case)
    else:unittest.main()
