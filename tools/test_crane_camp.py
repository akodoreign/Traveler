"""The camp on the meadow, the Crab lines and the three generals."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE="G060=12,G300,G301,G321,G346,G347,G348,G371,G377,G378,G351,G1649,G1660,G1227=25"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))

def route(k):
    def fresh(mid,x,z,steps,flags="",party="",choices="",extra=None):
        return (mid,x,z),steps,choices,True,21.0,party,flags,extra or []
    def load(mid,seed,steps,answers="",save=True):
        return (mid,seed),steps,answers,save,None,"","",[]
    night=["untilmap M214 62000","wait 5100",TRACE]
    report=["warp M217 19 14",*night]
    if k in ("part","crowd","united","bound","second","hire"):
        prior={"part":"solo","crowd":"four","united":"solo","bound":"spent","second":"eight","hire":"guest"}[k]
        return load("M212","shore_"+prior,report,"1" if k=="united" else "0")
    if k in ("back","old","back4","come","goro","over","march"):
        prior={"back":"part","old":"oldguest","back4":"oldcrowd","come":"crowd","goro":"second","over":"bound","march":"united"}[k]
        return load("M214","camps_"+prior,["warp M215 51 20","untilmap M215 20000","wait 1900","hold right 1220","wait 8650",TRACE],save=False)

    split="G352,G379,G353=1"
    night=split+",G380"
    sentries=night+",G354,G355"
    dawn=sentries+",G356=1,G357,G1227=26"
    crew="P100,P123,P132,P102,P103,P104,P105"
    approach=["hold right 815","wait 8350",TRACE]
    advance=["hold right 915","wait 10100",TRACE]
    meet=["face 113 25","wait 700",TRACE,"hold z 81","wait 8900",TRACE]
    if k!="no_captain":
        meet.extend(["goto 119.8 21 5700","goto 124 23 6800","face 124 25","wait 804",TRACE,
                     "hold z 83","wait 11460",TRACE])
    if k in ("both","front","rear","pair","vacant","without"):
        people={"front":"P123,P101,P132","both":crew,"rear":"P100,P123","pair":"P123","vacant":"","without":"P100"}
        flags=",G1363,G608" if k in ("both","front") else ",G1660=0" if k=="pair" else ""
        return fresh("M214",25,20,approach,split+flags,people[k])
    if k in ("full","lead","later","friend"):
        route={"full":"both","lead":"front","later":"rear","friend":"pair"}
        return load("M214","camps_"+route[k],["warp M215 51 20","untilmap M215 18000","wait 1750",*advance],save=False)
    if k=="withdraw":
        return load("M214","camps_crowd",["warp M214 4.7 20","wait 1030","hold left 540",
               "untilmap M210 34000","wait 3950",TRACE])
    if k=="again":
        return load("M210","camps_withdraw",["warp M217 19 10","wait 2740","goto 19 14 5500","face 19 16",
                    "wait 830",TRACE,"hold z 90","untilmap M214 20000","wait 3480",TRACE])
    if k in ("argument","news","missed","together","drum","no_split","no_captain"):
        both=k in ("together","drum")
        pre=sentries.replace("G353=1","G353=2") if both else sentries
        if k=="missed":pre+=",G348=0"
        if k=="no_split":pre+=",G380=0"
        who="P123" if k in ("drum","missed") else "P100"
        return fresh("M214",113,23.29,meet,pre,who,"0" if k in ("argument","drum")else "1")
    if k=="report":
        return load("M214","camps_other",["warp M214 113 23.29","wait 850",*meet],"1")
    if k=="afterwin":
        return load("M215","camps_win",["hold right 615","wait 6900",TRACE])
    if k=="ridge":
        return load("M214","camps_news",["warp M214 156 20","wait 600","hold right 570",
             "untilmap M215 33000","wait 3050",TRACE,"warp M215 40 21.20","wait 840","face 40 23",
             "wait 690",TRACE,"hold z 77","wait 3400",TRACE],"1")
    if k=="lane":
        return load("M215","camps_ridge",["warp M215 4 20","wait 790","hold left 490","untilmap M214 30000",
                  "wait 2830",TRACE,"hold right 865","untilmap M215 32000","wait 2710",TRACE])
    if k=="first":
        return fresh("M214",51,20,["hold right 1000","until G354 102000","wait 5100",TRACE],night,"P100,P102,P103")
    if k=="other":
        return load("M214","camps_first",["warp M214 83 20","wait 730","hold right 1050",
             "until G355 102000","wait 5300",TRACE])
    if k in ("leave","charm"):
        return fresh("M214",78,21.2,["face 78 23","wait 860",TRACE,"hold z 76","wait 5690",TRACE],
                    night+",G354","P100,P102","1" if k=="leave" else "0")
    if k in ("win","win2","early","stale","past","guard"):
        cases={"win":"P100,P102,P103","win2":"P123,P102,P103","early":"P100","stale":"",
               "past":"P100","guard":"P100"}
        v=dawn+{"past":",G358,G381,G359,G360=2,G383,G361,G1207","early":",G381,G360=2,G359",
                "stale":",G1660=0","win2":",G353=2"}.get(k,"")
        done=["hold right 847","until G358 140000","wait 725",TRACE]
        return fresh("M215",51,20,done if k.startswith("win")else advance,v,cases[k],extra=[])

    raise ValueError(k)
def engine(k):
    name="camps_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("camps_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/seed/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead="P104" if k in ("without","no_captain","guard") else "P100" if k=="front" else "P101",lv="82",party=party,
                 hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=401)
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



class TestCamp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import crane_camp
        cls.t=crane_camp
        maps=json.loads((PROJ/"data/map.json").read_bytes())
        cls.n=maps["M214"]["event"]
        cls.r=maps["M215"]["event"]

    def test_departure(self):
        t=self.t
        b=t.touch(self.n,4)
        self.assertEqual(b[:2],t.access())
        self.assertEqual(b[-1],t.setv("G380"))
        self.assertEqual(b[-2]["reqs"],t.SPLIT)
        branch=b[-2]["cmdblocks"][0]
        self.assertEqual(branch[0],t.PARTNER)
        self.assertEqual(branch[-4:],[*t.step("part",2420),t.DROPPED])
        self.assertNotIn("cmd_memberop",str(branch))
        self.assertNotIn("crossLeave",str(branch))

    def test_uji(self):
        t=self.t
        b=t.check(self.n,15)
        self.assertEqual(b[0],t.CAPTAIN)
        self.assertEqual(b[-1],t.CLEAR)
        self.assertNotIn(t.setv("G357"),b)
        fire=t.check(self.n,134)
        self.assertIn(t.setv("G357"),fire)
        choice=next(c for c in b if c["cmd"]=="cmd_choices")
        self.assertEqual(choice["cmdblocks"][1][0]["reqs"],[t.flag("G348")])
        self.assertIn("G356",str(choice["cmdblocks"][0]))
        together,report=next(c for c in fire if c.get("reqs")==[t.flag("W")])["cmdblocks"]
        self.assertIn("P100",together[2]["code"])
        self.assertEqual(report[2],t.PARTNER)
        self.assertEqual(report[-1]["text"],together[3]["cmdblocks"][1][0]["text"])
        self.assertIn("by the fire",str(report))
        self.assertNotIn("by the fire",str(together))

    def test_rope_line(self):
        t=self.t
        b=t.check(self.n,9)
        self.assertEqual(b[0],t.CAPTAIN)
        self.assertEqual(b[-1],t.CLEAR)
        self.assertIn("roll( 55)",str(b))
        self.assertIn("G355",str(b))
        self.assertEqual(self.n["#9#"]["page"][1]["reqs"],[t.flag("G355")])

    def test_dawn(self):
        t=self.t
        start=t.touch(self.r,7)
        self.assertEqual(start[:2],t.access())
        self.assertEqual(start[2]["reqs"],t.SPLIT+[t.flag('G380')])
        group=start[2]["cmdblocks"][0]
        self.assertEqual(group[0],t.PARTNER)
        self.assertEqual(group[-1],t.REJOIN)
        self.assertEqual(group[2:5],t.step("back",2290))
        self.assertIn("craneOverflow",group[-3]["code"])
        self.assertIn("P132",str(group[-2]))
        self.assertNotIn("P123",str(group))
        self.assertEqual(start[-1]["dest"]["mapid"],"M218")

    def test_fights(self):
        t=self.t
        for room,n,gid,key in ((self.n,8,33,"G354"),(self.n,13,34,"G355"),(self.r,7,35,"G358")):
            b=t.touch(room,n)
            j=next(i for i,c in enumerate(b) if c.get("gid")==gid)
            branch=b[j+1]
            self.assertEqual(branch["reqs"],[t.flag("RESULT",1)])
            self.assertEqual(branch["cmdblocks"][1][-1],t.RET)
            self.assertGreater(b.index(t.setv(key)),j+1)
            if n==7:
                self.assertGreater(b.index(t.setv("G381")),j+1)
                self.assertIn("craneRetry",str(branch))
            self.assertEqual(b[0],t.CAPTAIN)
            self.assertEqual(b.count(t.setv(key)),1)

    def test_original_actors(self):
        from copy import deepcopy
        import gen_maps
        def lines(row):
            if isinstance(row,list):
                return sum((lines(c) for c in row),[])
            if not isinstance(row,dict):return []
            if row.get("cmd")=="cmd_showmsg" and row.get("name"):return [row]
            return lines(row.get("cmdblocks",[]))
        for mid,raw,src,ids in (("M214",gen_maps.border_camp_night()[1].ev,self.n,[4,8,9,13,15]),
                                ("M215",gen_maps.border_ridge()[1].ev,self.r,[7])):
            for events in (deepcopy(raw),deepcopy(src)):
                prior=deepcopy(events)
                for _ in range(2):
                    self.t.stage({mid:{"event":events}})
                    for k,v in prior.items():
                        if k in ("#%d#"%n for n in ids):
                            self.assertEqual(lines(events[k]["page"][0]["cmdblock"]),lines(v["page"][0]["cmdblock"]))
                            self.assertEqual(events[k]["pos"],v["pos"])
                            self.assertEqual(events[k]["page"][0]["trigger"],v["page"][0]["trigger"])
                        else:self.assertEqual(events[k],v)
                if prior==src:self.assertEqual(events,src)


def verify(k):
    s=(OUT/("camps_"+k)/"log.txt").read_text(errors="replace")
    print(k,*[a for a in s.splitlines()if a.startswith(("[CAMP]","[CAMP-CAM]","[RT] MSG","[RT] CHOICE"))],sep="\n",flush=True)
    assert "BOT finished" in s and "(auto)" not in s and "BOT jump" not in s
    rows=re.findall(r"^\[CAMP\] (.+)$",s,re.M)
    first,last=rows[0],rows[-1]
    assert " E0 " in last or k in ("old","back4") and " E13124 " in first and " E13124 " in last
    for row in rows:
        ids=re.findall(r"\d(P\d\d\d)",row)
        assert len(ids)==len(set(ids))
    def same(*tokens):
        for token in tokens:assert token in last,(k,token,last)
    def tags(label,body):
        r=re.findall(r"^\[CAMP-CAM\] (\w+) 1 1 B(\d)(?: C(\d))?$",s,re.M)
        assert [tag for tag,b,c in r]==[label+str(x) for x in ((441,1290,2115) if label=="part" else (590,1440,2090))],r
        assert all(int(b)==body for tag,b,c in r)
        if k in ("both","full"):assert all(c!="1" for tag,b,c in r)
        if "[CAMP-WIPE]" in s:
            assert re.findall(r"^\[CAMP-WIPE\] \w+ (\d)",s,re.M)==["0"]*3
    if k in ("part","crowd","bound","second","hire","united","front","rear","both","pair","vacant"):
        assert s.count("Night. Shadows move between the tents.")==1
        if k=="united":
            same("M214 G1112100000","0P1011P100 X1"," H-")
            assert "peels away" not in s and "[CAMP-CAM]" not in s
            return
        same("M214 G1111100000")
        goro=k in ("bound","second","pair","vacant")
        tags("part",int(k in ("bound","vacant")))
        same(" HP123" if goro else " HP100")
        assert ("Hiruma Goro" if goro else "Hiruma Natsuko")+" peels away" in s
        if k=="front":same("0P1232P1013P132 X0")
        elif k=="both":same("0P1012P1233P1324P1025P1036P1047P105 X0"," T11 ")
        elif k=="crowd":same("0P1011P1022P1033P104 X1"," Z8/3 ")
        elif k=="part":same("0P101 X1")
        elif k=="bound":same("0P1011P1022P1033P1044P1055P1066P1077P124 X0")
        elif k=="second":same("0P1011P1022P1033P1044P1055P1066P107 X0")
        elif k=="rear":same("0P1012P123 X0")
        assert first.split(" N")[1].split(" H")[0]==last.split(" N")[1].split(" H")[0]
    elif k in ("back","old","back4","come","goro","over","march","full","lead","later","friend","early","stale","win","win2"):
        assert s.count("Dawn. Three Daidoji generals")==1
        dawn=next(r for r in rows if r.startswith("dawn M825"))
        assert "S0 " in dawn and ("G1112111100" if k in ("march","win2") else "G1111111100") in dawn
        if k in ("march","win2"):
            assert "[CAMP-CAM]" not in s and "comes back across the meadow" not in s
        else:
            tags("back",1)
            goro=k in ("stale","goro","over","friend")
            assert ("Hiruma Goro" if goro else "Hiruma Natsuko")+" comes back" in s
        rosters={"back":"0P1011P100 X1","old":"0P1011P100 X1","back4":"0P1011P1022P1033P1044P100 X1",
                 "come":"0P1011P1022P1033P1044P100 X1","goro":"0P1011P1022P1033P1044P1055P1066P1077P123 X0",
                 "over":"0P1011P1022P1033P1044P1055P1066P1077P124 X0","march":"0P1011P100 X1",
                 "full":"0P1011P1002P1233P1324P1025P1036P1047P105 X0",
                 "lead":"0P1001P1232P1013P132 X0","later":"0P1012P1237P100 X0",
                 "friend":"0P1011P123 X0","early":"0P1011P100 X0","stale":"0P1011P123 X0",
                 "win":"0P1011P1002P1023P103 X0","win2":"0P1011P1232P1023P103 X0"}
        assert rosters[k] in dawn,(k,dawn)
        if k in ("full","lead"):assert " T11 " in dawn
        if k in ("come","back4"):assert " Z8/3 " in dawn
        if k in ("old","back","back4","come","march"):
            assert first.split(" N")[1].split(" H")[0]==dawn.split(" N")[1].split(" H")[0]
        if k=="early":assert " S2 " in first
        if k in ("win","win2"):
            same("1111 T"," H-")
            assert "BOT flag G358 set" in s and "ARRIVE M218" in s
    elif k in ("withdraw","again"):
        same("G1111100000"," X1 "," Z8/3 HP100")
        if k=="withdraw":same("M210 ","0P1011P1022P1033P1044P100 X1")
        else:
            same("M214 ","0P1011P1022P1033P104 X1")
            assert " D6 " in s and "peels away" not in s
    elif k in ("news","report","argument","missed","together","drum","no_split"):
        same("M214 ","11100 T"," O26 ")
        assert s.count("buckling armour.")==1 and s.count("Objective: the ridge, before dawn.")==1
        assert ("Later, by the fire" in s)==(k not in ("together","drum","no_split"))
        assert ("didn't hear enough" in s)==(k=="missed")
        if k in ("news","report","argument"):same(" HP100")
        if k=="missed":same(" HP123")
        if k=="report":same("0P1012P1023P103 X0")
    elif k in ("first","other"):
        same("M214 G1111110000" if k=="first" else "M214 G1111111000","0P1012P1023P103 X0"," HP100")
        assert "BOT flag G35"+("4" if k=="first" else "5")+" set" in s
    elif k in ("leave","charm"):
        assert s.count("[RT] CHOICE ")==1
        if k=="leave":same("G1111110000")
    elif k=="no_captain":
        same("M214 G1111111000","0P1041P100 X0")
        assert s.count("Bring Rensei to speak to him.")==1 and "buckling armour." not in s
    elif k in ("guard","without","past"):
        assert "[CAMP-CAM]" not in s and not re.search(r"^\[RT\] MSG .*Hiruma ",s,re.M)
        if k=="past":same("M215 G1111111111"," S2 "," H-")
        elif k=="guard":same("M215 G1111111100","0P1041P100 X0")
        else:same("M214 G1111000000","0P1041P100 X0")
    elif k in ("ridge","lane"):
        same("M215 G1111111100"," HP100")
        if k=="ridge":assert s.count("A small stone shrine")==1 and "CHOICE 1: Leave it be." in s
    elif k=="afterwin":
        assert "Dawn. Three Daidoji generals" not in s
        same("G1111111111"," H-")
    else:raise ValueError(k)

if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
