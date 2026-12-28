"""Honored Treaty City. --engine all, then --verify all. Save chains ordered below.
Without prior ccea8bbe controls the full route starts fresh at the outdoor entrance.
"""
from pathlib import Path
import json
import re
import sys
import uuid
import unittest
from copy import deepcopy
from test_untouched_tea import BASE
import playbot

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
OUT=ROOT/"_art/preview/bot"
CASES="closed courtclosed west leave threshold glass notes follow record east reverse prior".split()
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS=BASE+",G1730,G1731,G1230,G1926,G1734=1,G622,G630,G619,G1227=246"
def visit(x,z,X,Z,shot,mid="M628"):
    return [f"goto {x} {z} 7800",f"face {X} {Z}","wait 441",CHECK,"shot @name_"+shot,"hold z 115","wait 1304",
          f"untilmap {mid} 32000","wait 1180",CHECK,"shot @name_"+shot+"_after"]

LOBBY=["goto 21 12 6500","goto 21 18.8 8100"]
ENTER=LOBBY+visit(17,19.5,17,22,"wing")
SEAL=visit(22,14,22,17,"seal")
LAMP=visit(14,10,14,12,"lamp")
MAID=visit(31.5,12,34,12,"maid")
WEST=["goto 12 14 7900"]+visit(12,21.2,12,24,"west")
EAST=["goto 32 14 7900"]+visit(32,21.2,32,24,"east")
WEST_AISLE=["goto 12 14 7900"]
BACK=["goto 32 14 7800"]
EXIT=visit(22,10,22,7.5,"exit","M935")
START=["wait 5300",CHECK,"shot @name_start"]
def run(case,steps,start="M935",x=17,z=10,party="P102",flags=FLAGS,save=False,extra=()):
    name="envoy_"+case
    steps=[s.replace("@name",name) for s in steps]
    target=Path("tmp")/("envoy_"+uuid.uuid4().hex+".bin")
    args=["envoytrace "+case,"clock 12.48",*extra]
    if save:args.append(f"envoysave {target.as_posix()} {steps.count(CHECK)}")
    _,late=playbot._launch(name,start,x,z,steps+["wait 625"],vars_=flags,party=party,lead="P104",lv="51",choice="1",extra=args,hidden=True,quiet=True,fast=True,secs=485)
    src=Path(playbot.TOOL)/target
    if save and src.exists():
        (OUT/name/"state.bin").write_bytes(src.read_bytes());src.unlink()
    assert not late,case
    return read_result(case)

PAVEMENT=["goto 17 18.8 6100","goto 21 18.8 5400","goto 21 10 7100","goto 17 10 6200","hold down 376","untilmap M285 28000","wait 1873",CHECK,"shot @name_out"]
INN=["goto 92 26.5 6400","hold up 336","untilmap M935 28000","wait 2230",CHECK,"shot @name_inn"]
CLOSED=LOBBY+visit(17,19.5,17,22,"bar","M935")

def load(seed,case,steps,save=False,extras=(),mid="M628"):
    payload=(OUT/seed/"state.bin").read_bytes()
    assert len(payload)>1024
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot=next(saves/f"save{n:03d}.bin" for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
    with slot.open("xb") as f:
        f.write(payload)
    try:
        return run(case,[f"untilmap {mid} 29000","wait 8650",CHECK,*steps],"M903",17,11,party="",flags="G000",
             save=save,extra=["loadsave "+slot.stem[4:],"tank",*extras])
    finally:
        if slot.exists() and slot.read_bytes()==payload:slot.unlink()


def engine(case):
    if case=="closed":
        return run(case,START+CLOSED+PAVEMENT+INN,party="",flags=BASE+",G622,G630,G619")
    if case=="courtclosed":
        return run(case,START+CLOSED+PAVEMENT+INN,flags=FLAGS+",G1732")
    if case=="west":
        return run(case,START+INN+ENTER+WEST,"M285",92,25,save=True)
    if case=="leave":
        return load("envoy_west",case,WEST+WEST_AISLE+EXIT,save=True)
    if case=="threshold":
        return load("envoy_leave",case,PAVEMENT,mid="M935",save=True)
    if case=="glass":
        return load("envoy_threshold",case,INN+ENTER+EAST+BACK+LAMP,mid="M285",save=True)
    if case=="notes":
        return load("envoy_glass",case,MAID+SEAL+EXIT+PAVEMENT,save=True)
    if case=="follow":
        return load("envoy_notes",case,INN+ENTER+LAMP+SEAL+MAID+EAST+BACK+WEST+WEST_AISLE+EXIT+PAVEMENT,mid="M285")
    if case=="record":
        return load("envoy_notes",case,["warp M653 56 9","wait 1740","until G1709 325000","untilmap M653 77000","wait 1600",CHECK,
         "shot @name_court","warp M297 83 15","wait 3180","untilmap M297 42000",CHECK,"shot @name_end"],
         mid="M285",extras=["mini atone","minishot envoy_record"])
    if case=="east":
        return run(case,START+ENTER+SEAL+MAID+EAST+BACK+EXIT,party="P133,P132,P131",flags=FLAGS.replace("G1734=1","G1734=0")+",G293=7,G294=2",save=True)
    if case=="reverse":
        return load("envoy_east",case,ENTER+LAMP+WEST+WEST_AISLE+EXIT,mid="M935")
    if case=="prior":
        return run(case,START+ENTER+EAST+BACK+SEAL+LAMP+MAID+EXIT,party="",flags=FLAGS.replace("G1734=1","G1734=0")+",G1712,G1713,G1725")
    if case=="earlier":
        return load("brief_return",case,["warp M285 92 25","wait 4210",CHECK,"hold up 608"]+INN[2:]+ENTER+MAID+LAMP+WEST+WEST_AISLE+EXIT,mid="M940")
    raise KeyError(case)

class Envoys(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.maps={mid:raw[mid] for mid in ("M285","M935","M628","M338")}
        cls.room=raw["M628"]["event"]
        cls.gv=json.loads((PROJECT/"data/gvar.json").read_bytes())

    def test_evidence(self):
        import envoy_house as eh
        from test_camellia_dawn import commands
        from hashlib import sha256
        self.assertFalse(eh.clues(self.maps["M285"]["event"]))
        for n,pos,fl in ((192,[22,17],"G1712"),(193,[12,24],"G1713"),(3,[32,24],"G1713"),
                         (194,[14,12],"G1714"),(195,[34,12],"G1725")):
            e=self.room[f"#{n}#"]
            self.assertEqual(e["pos"][::2],pos)
            self.assertEqual(e["mdlid"],"EP619" if n==195 else "CE000")
            self.assertEqual(e["reqs0"],[eh.flag("G1730")])
            first=e["page"][1]
            self.assertEqual(first["reqs"],eh.OPEN+[eh.flag(fl,False)])
            self.assertEqual(first["cmdblock"][0]["reqs"],first["reqs"])
            self.assertEqual(e["page"][2]["reqs"],eh.OPEN+[eh.flag(fl)])
            self.assertEqual([c for c in commands(e) if c.get("lvar")==fl],[eh.setv(fl)])
            self.assertFalse(any(c.get("lvar") in ("G1730","G1731","G1732","G1227","G698") for c in commands(e)))
        self.assertEqual(self.room["#2#"]["mdlid"],"EP202")
        self.assertEqual(self.room["#2#"]["reqs0"],eh.OPEN)
        for room in (3,193):
            nodes=[self.room[f"#{n}#"] for n in (192,room,194,195)]
            lines=[json.dumps(c,sort_keys=True) for c in commands(nodes)
                   if c["cmd"]=="cmd_showmsg" and not c["text"].startswith("Search the ")]
            self.assertEqual(len(lines),27)
            # All original ccea8bbe captions, speakers, voice references and acting.
            self.assertEqual(sha256(json.dumps(sorted(set(lines))).encode()).hexdigest(),
                             "2c1984c58dacda14a94a44ec8aaba9af167dc66d936b974bc8dc78546c61475d")
            self.assertEqual([c["code"] for c in commands(nodes) if "trialFound" in c.get("code","")],
                    ['::Rokugan.trialFound( "'+k+'");' for k in ("E02","E03","E04")])

    def test_rebuild(self):
        import gen_maps,stage_quests,envoy_house as eh
        m={mid:deepcopy(v) for mid,v in self.maps.items()}
        gv=deepcopy(self.gv)
        eh.apply(m,gv)
        self.assertEqual((m,gv),(self.maps,self.gv))
        for mid in ("M285","M935"):
            fresh=deepcopy(gen_maps.make(mid)[1].ev)
            if mid=="M285": self.assertEqual(len(eh.clues(fresh)),4)
            stage_quests.retain_coast(mid,fresh,self.maps[mid])
            m[mid]["event"]=fresh
            eh.apply(m,gv)
            eh.apply(m,gv)
            self.assertEqual(m["M628"],self.maps["M628"])
            self.assertFalse(eh.clues(m["M285"]["event"]))
            inn=m["M935"]["event"]
            portal=inn["#1#"]["dest"]["evid"]
            self.assertEqual(m["M285"]["event"][f"#{portal}#"]["dest"],dict(evid=1,mapid="M935"))
            self.assertEqual(inn["#4#"],self.maps["M935"]["event"]["#4#"])
            self.assertEqual(gv,self.gv)
        for mid in ("M935","M628"):
            bad=deepcopy(self.maps)
            del bad[mid]["event"]["#4#" if mid=="M935" else "#2#"]["memo"]
            with self.assertRaises(ValueError): eh.apply(bad,gv)
        with self.assertRaises(ValueError): eh.apply(m,{"G1757":{"type":1}})

    def test_hall(self):
        import gen_maps,envoy_house as eh,exittour
        lobby=self.maps["M935"]["event"]
        self.assertEqual(lobby["#2#"]["mdlid"],"EP339")
        self.assertEqual(lobby["#3#"]["mdlid"],"EP212")
        import lantern_memorial
        expected=eh.passage()
        expected["page"].append(lantern_memorial.desk())
        self.assertEqual(lobby["#4#"],expected)
        self.assertEqual(lobby["#4#"]["page"][1]["reqs"],eh.OPEN)
        self.assertEqual(self.room["#1#"]["page"][0]["cmdblock"],[eh.go("M935",8.5,9.65)])
        self.assertFalse(self.room["#1#"].get("reqs0"))
        self.assertEqual([e for e in self.room.values() if e.get("moveaction")=="rt_follow"],
                    [e for e in self.maps["M338"]["event"].values() if e.get("moveaction")=="rt_follow"])
        m,e=gen_maps.make("M935")
        seen,blocked,height=exittour.reach_map(m,e)
        for x,z in ((17,10),(21,12),(21,18),(17,19),(17,22)):
            self.assertTrue(seen[z,x] and not blocked[z,x] and height[z,x]==2)
        self.assertEqual(self.maps["M628"]["size"],[44,64,34])
        self.assertTrue((PROJECT/"data/mapdata/M628.bw").is_file())
        root=PROJECT/"resource/native_environment"
        scene=json.loads((root/"rows/M628.json").read_bytes())
        self.assertEqual(scene["terrain"],"envoy_hall")
        for cue in ("hall","gate","doors","bar","glass","left","right","lamp","drop"):
            for ext in ("mdl","pm"):
                self.assertGreater((root/f"envoy_{cue}.{ext}").stat().st_size,48)


def distinct(xs):
    values=[]
    for x in xs:
        if not values or x!=values[-1]:values.append(x)
    return " ".join(values)


def read_result(case):
    log=(OUT/("envoy_"+case)/"log.txt").read_text(errors="replace")
    def get(tag=""):
        return [s.split() for s in re.findall(r"\[GUEST"+tag+r"\] (.*)",log)]
    rows,marks,team,ctrl,inn=get(),get("-MARK"),get("-TEAM"),get("-ROOM"),get("-INN")
    assert rows and "BOT finished" in log,case
    assert not any(x in log for x in ("NOT reached","NOT set","STUCK","BOT threw","BOT jump","BOT detour",
        "AN ERROR","Exception in thread","runtime error","EventRunner ERROR","compile error","missing scene actor")),case
    assert not re.search(r"BOT evalf [^\n]+ threw ",log),case
    paths={
        "closed":"M935 M285 M935","courtclosed":"M935 M285 M935","west":"M285 M935 M628",
        "leave":"M628 M935","threshold":"M935 M285","glass":"M285 M935 M628",
        "notes":"M628 M935 M285","follow":"M285 M935 M628 M935 M285",
        "east":"M935 M628 M935","reverse":"M935 M628 M935","prior":"M935 M628 M935",
        "earlier":"M940 M285 M935 M628 M935","record":"M285 M653 M297",
    }
    routes={
        "closed":"00000","courtclosed":"00000","west":"00000 00001","leave":"00001",
        "threshold":"00001","glass":"00001 01000 01100","notes":"01100 01110 11110",
        "east":"00000 10000 10010 10012","reverse":"10012 10112 11110","prior":"11010 11110",
        "follow":"11110","earlier":"00000 00010 00110 00111","record":"11110",
    }
    assert distinct(r[0] for r in rows)==paths[case],(case,rows)
    assert distinct("".join(r[1:6]) for r in rows)==routes[case],(case,rows)
    assert len(rows)==len(team)==len(marks),(case,len(rows),len(marks))
    if case not in ("closed","courtclosed","west","east","prior"):
        assert "LOADSAVE done on "+rows[0][0] in log,case
    if case in ("west","leave","threshold","glass","notes","east"):
        assert "[GUEST-SAVE] "+rows[-1][0] in log and (OUT/("envoy_"+case)/"state.bin").stat().st_size>1024
    full=case in ("east","reverse")
    expected=["P104","P133","P132","P131"] if full else (["P104"] if case in ("closed","prior") else ["P104","P102"])
    assert [s.split("+")[0] for s in team[0]]==expected,(case,team[0])
    for i,(r,point,t) in enumerate(zip(rows,marks,team)):
        here=r[0]
        if case!="record":
            assert t==team[0],(case,t,team[0])
            assert r[6:9]==[str(int(case!="closed")),str(int(case=="courtclosed")),"0"]
            assert r[9]==("257" if case=="closed" else "246")
        assert point[3:]==(["7","2"] if full else ["0","0"]),(case,point)
        if here=="M935":
            assert inn.pop(0)==["1",str(int(case in ("closed","courtclosed")))]
        door,glass,lamp,maid,first=map(int,r[1:6])
        if here=="M628":
            assert ctrl.pop(0)==["1","1","1",str(int("P102" in expected)),"0",str(int(bool(first))),"0",str(lamp)],(case,r)
        if case in ("closed","courtclosed"):
            assert r[10]==("M940" if case=="closed" else "M574")
            continue
        if here not in ("M285","M935","M628"):continue
        if first:goal=["M628","16.00" if first==1 else "6.00","12.00"]
        elif not door:goal=["M628","11.00","8.50"]
        elif not glass:goal=["M628","6.00","12.00"]
        elif not lamp:goal=["M628","7.00","6.00"]
        elif not maid:goal=["M628","17.00","6.00"]
        elif here=="M935":goal=["M935","7.25","7.75"]
        else:goal=["M285","13.50","22.00"]
        assert r[10:13]==goal,(case,r,goal)
        if goal[0]==here:
            assert point[:3]==goal,(case,point,goal)
        else:
            hop,x,z,w,d={("M285","M628"):("M935",46,14,1.4,.8),("M935","M628"):("M628",8.5,11,1.2,.74),
                         ("M628","M285"):("M935",11,3.75,1.3,.78),("M935","M285"):("M285",8.5,4,1.4,.9)}[here,goal[0]]
            assert point[0]==hop and abs(float(point[1])-x)<=w+.01 and abs(float(point[2])-z)<=d+.01,(case,r,point)
    assert not ctrl and not inn
    beats=get("-BEAT")
    acts={"D":"seal1410 red1060","G":"glass1270 pick1390 melt790 melt1480 palm695",
          "L":"lamp1392 raise891 lower1086 tracks1840 trail1550","M":"witness1220 question847 reply815 match738",
          "S":"bare1200 cold915"}
    plan={"west":"S","glass":"GL","notes":"MD","east":"DMS","reverse":"LG","prior":"L","earlier":"MLS"}.get(case,"")
    assert [b[0] for b in beats]==" ".join(acts[key] for key in plan).split(),(case,beats)
    for b in beats:
        assert b[1]==b[4]=="1"
        if b[0]=="lower1086":assert b[5]=="0"
        if b[0]=="tracks1840":assert b[5]=="1"
        if b[0]=="pick1390":assert b[2:4]==["1","0"]
        if b[0]=="melt790":assert b[2:4]==["1","1"]
        if b[0]=="palm695":assert b[2:4]==["0","0"]
    assert log.count("(Added to the court record.)")==sum(c in plan for c in "DGL"),case
    assert log.count("The Council has sealed the envoys' wing.")==int(case in ("closed","courtclosed"))
    if case=="leave":assert "Search the east room" in log
    if case=="follow":assert log.count("already in the record.")>=5
    if case=="record":
        assert "-rttrialrec" not in log
        assert rows[-1][8]=="1" and rows[-1][10:13]==["M297","42.00","8.50"]
        assert "trial: round 1 begins" in log
        assert "record 7 evidence" in log
        assert all("trial: present "+eid in log for eid in ("E02","E03","E04"))
        assert "trial: verdict 1" in log
    print(case,"PASS",paths[case],routes[case],flush=True)

if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in CASES if sys.argv[2]=="all" else sys.argv[2:]:
            if sys.argv[1]=="--engine":engine(case)
            else:read_result(case)
    else: unittest.main()
