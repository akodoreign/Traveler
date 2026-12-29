"""The sealed stacks and the box on shelf nine."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE=("G060=12,G300,G301,G321,G362,G385,G386,G388,G389,G390,G391,G392,G393,G394,G395,"
      "G396,G399,G400,G401,G402,G403,G414,G415,G417,G418,G1227=234")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def route(k):
    def start(wing,x,z,commands,flags="",answers="",party="",extras=None):
        return ("M233" if wing else "M232",x,z),commands,answers,True,13.1,party,flags,extras or []
    def load(seed,commands,answers="",extras=None):
        return ("M233",seed),commands,answers,True,None,"","",extras or []
    fight=["hold up 1650","until G420 112000","wait 4700",TRACE]
    reach=["goto 31.75 15.88 7600","face 29.82 16.06","wait 700",TRACE]
    take=reach+["hold z 110","until G425 22500","wait 4150",TRACE]
    if k=="retreat":
        return start(True,32,9,["hold up 1650","wait 38900",TRACE],"G419,G1226",extras=["stacks_retreat"])
    if k=="victory":return start(True,32,9,fight,"G419")
    if k=="retry":return load("retreat",fight)
    if k=="seal":return load("victory",take)
    if k=="between":return load("between",take)
    if k=="last":
        return load("seal",["goto 34 17.58 7400","face 34 19","wait 880",TRACE,
                            "hold z 100","until G424 17600","wait 5400",TRACE],"1")
    if k=="missing":return start(True,32,9,["hold up 1080","wait 3800",TRACE],"G419")
    if k=="absent":return start(True,32,13.5,reach+["hold z 100","wait 3300",TRACE],"G419,G420")
    if k in ("legacy","slot","held","active"):
        party=dict(slot="P100,P102,P103,P105,P106,P107,P101",active="P102,P101").get(k,"")
        return start(True,32,13.5,take,"G419,G420"+(",G293=8,G294=3" if k=="active" else ""),
                     party=party,extras=["item I147x1"] if k=="held" else [])
    exit_room=["goto 32 7.9 5300","goto 10.75 10.1 11600","wait 280",TRACE,"goto 7 10.1 5300","wait 210",TRACE,"hold down 416","untilmap M232 18500","wait 6800",TRACE]
    if k=="down":return load("retry",exit_room)
    if k=="above":
        back=["face 46 20","wait 540","goto 46 20 3800","untilmap M233 14500","wait 7800",TRACE]
        return ("M232","down"),back,"",True,None,"","",[]
    if k=="reopen":return load("above",["goto 10.8 10 5300","goto 31.8 8 15000"]+take)
    if k=="stale":return start(True,32,9,["hold up 930","wait 2700",TRACE],"G419,G425,G426,G434,G1207,G1227=239")
    if k=="done":return load("stock_box",reach+["hold z 92","wait 4700",TRACE],"1")
    if k in ("flagged","carried","locker"):return load(dict(flagged="flag",carried="owned",locker="archive")[k],take)
    if k=="came":
        return load("reserve",reach+["hold z 94","wait 3200",TRACE,"evalf "+str(Path(__file__).resolve().with_name("shelf_swap.sk")),"wait 4000"]+take)
    raise ValueError(k)


def engine(k):
    name="shelf_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("shelf_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("crane_pause_between" if seed=="between" else "shelf_"+seed)/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead="P104" if k in ("slot","active","absent","missing")else"P101",lv="82",party=party,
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


def verify(k):
    folder=OUT/("shelf_"+k)
    log=(folder/"log.txt").read_text(errors="replace")
    logs=[s for s in log.splitlines() if s.startswith(("[STACK]","[STACK-CAM]","[STACK-GOAL]","FORCE END","[RT] MSG"))]
    print(k,*logs,sep="\n",flush=True)
    assert "BOT finished" in log and not re.search(r"BOT jump|BOT detour|BOT NOT reached|AN ERROR|BOT STUCK",log) and "(auto)" not in log
    states=[s for s in logs if s.startswith("[STACK] ")]
    assert len(states)>=3
    last=states[-1]
    gift=log.count("Got The Empress of Nothing.")
    clear=k in ("victory","retry")
    if k=="retreat" or clear:
        assert log.count("[STACK-CAM] appear1500 1 1")==1
        assert log.count("[STACK-CAM] bar500 1 1")==1
        assert not gift and " I0/0 " in last
        if k=="retreat":
            assert "[STACK-ESCAPE]" in log and re.search(r"FORCE END\.+ 0",log)
            assert " G1100000 " in last and " O234 " in last
        else:
            assert "[STACK-CAM] seal720 " in log and " G1110000 " in last
            assert logs[-1]=="[STACK-GOAL] M233 14.910 8.030"
    elif k in ("missing","absent"):
        assert not gift and " I0/0 " in last and "Bring Kakita Rensei" in log
        assert "[STACK-CAM]" not in log
        assert log.count("Bring Kakita Rensei")==1 and "The third lectern" not in log
        assert " G1110000 " in last if k=="absent" else " G1100000 " in last
    elif k in ("down","above","done","stale"):
        assert not gift and "[STACK-CAM]" not in log and "[STACK-ESCAPE]" not in log
        if k=="down":
            assert last.startswith("[STACK] M232 ") and " G1110000 " in last and " I0/0 " in last
        elif k=="above":
            assert last.startswith("[STACK] M233 ") and " G1110000 " in last and " I0/0 " in last
        elif k=="done":
            assert " I1/0 " in last and " D86 " not in log
        else:
            assert " I0/0 " in last and " O239 " in last and " D86 " not in log
    elif k=="last":
        assert " G1111100 " in last and not gift and " O235 " in last and " I1/0 " in last
    else:
        assert " G111"+("1" if k=="between" else "0")+"100 " in last
        assert gift==int(k not in ("held","carried","locker")) and " O235 " in last
        assert (" I0/1 " if k=="locker" else " I1/0 ") in last
        if k=="came":
            assert "Bring Kakita Rensei back" in log and "[STACK-TRADE] P101" in log
            assert "0P1047P101 " in last
        if k=="slot":assert "7P101 " in last
        if k=="active":assert " H8/3" in last
        if k in ("seal","reopen","between","flagged"):
            assert logs[-1]=="[STACK-GOAL] M555 37.000 25.500"
        assert " D86 " in log
        for tag in ("open730","open1460","read860","read1690"):
            assert re.search(r"\[STACK-CAM\] "+tag+r" [01] 1",log),tag
        assert "The Empress of Nothing. Written by" in log


CASES=("retreat retry down above reopen victory seal last legacy between slot active missing absent held stale").split()
# Optional historical snapshots from a pre-change build. The stock_box snapshot
# includes the old premature victory. Never treat this party as a fresh victory.
OLDER=("flagged carried locker came done").split()


class TestNinth(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import archive_quest
        cls.s=archive_quest
        cls.e=json.loads((PROJ/"data/map.json").read_bytes())["M233"]["event"]
        cls.g=cls.e["#5#"]["page"][0]["cmdblock"][0]
        cls.c=cls.e["#86#"]["page"][0]["cmdblock"]

    def test_guardian(self):
        a,s=self.g["cmdblocks"][0],self.s
        self.assertEqual(self.g["reqs"],[s.flag("G420",False),*s.WAITING])
        self.assertEqual(a[0],s.CAPTAIN)
        self.assertEqual(a[1]["cmdblocks"][0][-1]["cmd"],"cmd_ret")
        i=next(i for i,b in enumerate(a)if b.get("gid")==46)
        self.assertEqual(a[i+1],s.retreat(16.,5.24))
        self.assertEqual(a[i+2],s.setv("G420"))
        self.assertEqual(a.count(s.setv("G420")),1)
        self.assertNotIn("I147",json.dumps(a))
        self.assertIn("sealed with Imperial wax",json.dumps(a))

    def test_box(self):
        a,c,s=self.e["#86#"],self.c,self.s
        self.assertEqual(a["reqs0"],s.PENDING)
        self.assertEqual(a["pos"],[29.82,2,16.06,2])
        self.assertEqual(a["page"][0]["trigger"],1)
        self.assertEqual(c[0],s.CAPTAIN)
        n=c.index(s.HAVE_PLAY)
        grant=c[n+1]
        self.assertEqual(grant["reqs"],[s.flag("W",False)])
        gift,line=grant["cmdblocks"][0]
        self.assertEqual((gift["itemid"],gift["num"],gift["op"]),("I147",1,0))
        self.assertEqual(line["text"],"Got The Empress of Nothing.")
        self.assertEqual(c[n+2]["code"],"::rpgstage.searchpush = 0;")
        self.assertEqual(c[n+3],s.setv("G425"))
        self.assertEqual(c[-1],dict(s.setv("G1227",235),desc="Shelf nine"))
        self.assertIn("The third lectern",c[-2]["cmdblocks"][0][0]["text"])
        self.assertIn("north garden",c[-2]["cmdblocks"][1][0]["text"])

    def test_collision(self):
        for bad in (dict(self.e["#86#"],name="*villager-86"),
                    dict(self.e["#86#"],reqs0=[])):
            room=dict(self.e)
            room["#86#"]=bad
            with self.assertRaises(ValueError):
                self.s.stage({"M233":{"event":room}})

    def test_generation(self):
        import gen_maps
        raw=gen_maps.archives_3()[1].ev
        self.assertEqual(raw["#5#"]["pos"],self.e["#5#"]["pos"])
        keep=deepcopy(raw)
        for _ in range(2):
            self.s.stage({"M233":{"event":raw}})
            self.assertEqual(raw["#86#"],self.e["#86#"])
            self.assertEqual(raw["#5#"],self.e["#5#"])
            for k,v in keep.items():
                if k!="#5#":self.assertEqual(v,raw[k],k)

    def test_route(self):
        plug=PROJ/"plugin/rokugan"
        self.assertIn(self.s.GOAL,(plug/"RokuganMarker.sk").read_text(encoding="utf8"))
        rows=(plug/"RokuganMarkerData.sk").read_text(encoding="utf8").splitlines()
        box,=[s for s in rows if '["M233", 14.91, 8.03' in s]
        self.assertIn('["G420", "==", true]',box)
        for f in self.s.WAITING:
            self.assertIn('["'+f["lvar"]+'", "==", false]',box)
        self.assertTrue(any('["M555", 37.0, 25.5,' in row for row in rows))


if __name__=="__main__":
    if len(sys.argv)<3 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Specify --engine or --verify and all, or one or more case names")
    for k in CASES if sys.argv[2]=="all" else sys.argv[2:]:
        if k not in CASES+OLDER:raise ValueError(k)
        (engine if sys.argv[1]=="--engine" else verify)(k)
