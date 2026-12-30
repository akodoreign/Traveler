"""Cove Fort, Chihaya's mooring, the shipwright and the inland gate."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import tempfile
import unittest
import uuid
from unittest.mock import patch

import cove_rope as d
import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE=("G060=12,G300,G301,G302,G303,G309,G310,G312,G313,G321,G329,G332,G333,G334,G335,G338,G339,G341,"
      "G343,G344,G345,G346,G347,G351,G352,G354,G355,G357,G358,G361,G362,G369,G371,G377,G378,G379,"
      "G380,G381,G383,G384,G385,G386,G388,G389,G1242,G1660,G1760,G1227=241")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CASES=("leave harbor request repeat pair lone fall retry hand done repair sail inland back transfer order held other slot absent visit").split()
# Optional controls use the original release's save snapshots from these three cases.
OLD_CASES=("legacy","old","empty")


def route(k):
    def new(x,z,steps,flags="",answers="",party="",extras=None):
        return ("M222",x,z),steps,answers,True,13.4,party,flags,extras or []
    def load(seed,steps,mid="M222",answers=""):
        return (mid,seed),steps,answers,True,0.,"","",[]
    win=["hold down 1220","until G390 102500","wait 6850",TRACE]
    east=["goto 80.75 19.5 4950","goto 80.75 15.12 4700"]
    letter=["face 80.75 12.8","wait 540",TRACE,"hold z 75"]
    if k in ("old","empty","done","visit"):letter+=["wait 5700"]
    else:letter+=["until G391 61800","wait 2300"]
    pay=["face 31 14","wait 690",TRACE,"hold z 69","wait 14800",TRACE]
    coast=["goto 35 14.2 6300","goto 51 14.4 13100","goto 52 22.8 8300","goto 75 22.8 15500"]
    crossing=["goto 75 36.7 12400","hold up 1150","untilmap M495 19500","wait 4870",TRACE]
    inland=["goto 42 14 3700","hold down 1140","untilmap M222 16500","wait 5720",TRACE]
    repaired="G1761,G1762,G1763,G1764,G1765"
    if k in ("pair","lone"):
        steps=["face 88 15","wait 710",TRACE,"hold z 124","until G389 22400","wait 3790",TRACE,
               "face 88 15","wait 580",TRACE,"hold z 111","wait 2300",TRACE,
               "goto 88 21.2 4900","goto 37 21.2 33000","goto 37 16.8 4600","face 37 14",
               "wait 640",TRACE,"hold z 124","untilmap M221 19500","wait 9730",TRACE,
               "goto 59.8 16.4 4600","face 60 18","wait 680",TRACE,"hold z 124",
               "untilmap M490 26000","wait 5820",TRACE]
        return ("M220",88,17.6),steps,("000" if k=="pair" else "100"),True,19.4,"","",[]
    if k in ("request","repeat"):
        check=["face 31 14","wait 610",TRACE,"hold z 76","wait 7500",TRACE]
        if k=="repeat":return load("request",check,answers="0")
        return new(30.78,17.56,check,"G390,G387")
    if k=="fall":
        return new(75,23.4,["hold down 1220","wait 43400",TRACE],"G387",extras=["leave_cove"])
    if k=="retry":return load("fall",win)
    if k=="inland":return load("sail",crossing)
    if k=="back":return load("inland",inland+["goto 75 24 11600",TRACE],"M495")
    if k=="hand":return load("retry",east+letter)
    if k=="old":return load("old_run",east+letter)
    if k=="empty":return load("signed",east+letter)
    if k=="legacy":return load("lost",east+letter)
    if k=="held":return new(75,23.4,east+letter,"G390",extras=["item I144x1"])
    if k=="done":return load("hand",letter)
    if k in ("leave","harbor"):
        # The shipwright can meet Chitosa here if the inland ambush was bypassed.
        # Take her four-person group in a real battle before paying for the repair.
        boarded=k=="harbor"
        check=["face 31 14","wait 660",TRACE,"hold z 104","until G392 134000"]
        if boarded:check+=["untilmap M221 36000"]
        check+=["wait 7450",TRACE]
        items="item I575x1,I576x1,I577x1"
        return new(31,17.3,check,"G1761,G1762,G1763,G1764","0" if boarded else "1",extras=[items])
    if k in ("repair","order"):
        flags=repaired+(",G387,G390,G391" if k=="order" else "")
        items="item I575x1,I576x1,I577x1"+(",I144x1" if k=="order" else "")
        return new(31,17.3,pay,flags,"1",extras=[items])
    if k=="sail":return load("repair",coast+win)
    if k=="transfer":return load("back",east+letter)
    if k=="other":return new(75,23.4,east+letter,"G390,G387,G293=8,G294=3",party="P101")
    if k=="slot":return new(75,23.4,east+letter,"G390,G387",party="P100,P102,P103,P105,P106,P107,P101")
    if k=="absent":return new(75,23.4,["hold down 855","wait 4320",TRACE],"G1321")
    if k=="visit":return new(75,23.4,east+letter,"G390,G1321")
    raise ValueError(k)


def engine(k):
    name="rope_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("rope_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=(BASE.split(",G386")[0]+",G1242,G1660" if k in ("pair","lone") else BASE)+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("rope_"+seed)/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead="P104" if k in ("slot","other","absent","visit")else"P101",lv="82",party=party,
                 hidden=True,laptop=k in ('pair','lone','repair','leave','harbor','fall','other','legacy','sail','done','visit'),quiet=True,fast=True,extra=args,secs=401)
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


def states(log):
    return re.findall(r"^\[ROPE\] (M\d+) ([\d.]+) ([\d.]+) ([\d.]+) (\d{8}) (\w+) (\d+) O(\d+) D(-?\d+) I(\d+) H(\d+/\d+)$",log,re.M)


def verify(k):
    path=OUT/("rope_"+k)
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
        src=(OUT/("rope_"+where[1])/"log.txt").read_text(errors="replace")
        prev=states(src)[-1]
        assert "LOADSAVE done" in b and prev[0]==first[0]==where[0]
        assert prev[4:6]==first[4:6] and prev[7]==first[7] and prev[9:]==first[9:],(prev,first)
    assert all(r[5]==first[5] and r[10]==first[10] for r in rows)
    if k in ("pair","lone"):
        assert first[0]=="M220" and last[0]=="M490" and "M221" in [r[0]for r in rows]
        assert " D3 " in b and last[4][5]=="1" and last[7]=="241"
        assert int(last[4][0])==int(k=="pair")
        answer=("My ship follows yours, Kakita-sama." if k=="pair" else "Go on, Crane.")
        assert b.count(answer)==1 and b.index(answer)>b.index("hold,z,111")
        assert b.count("Ally with me. I bring a second ship")==1
        assert " D8 " in b and " D13 " in b
        assert "[ROPE-GOAL] M220 44.000 7.500" in b
        assert "[ROPE-GOAL] M220 44.000 7.500" not in b.split("[RT] CHOICE",1)[1]
    else:assert first[4][0]==last[4][0]
    assert "".join(re.findall(r"^\[RT\] CHOICE (\d+):",b,re.M))==choices
    encounter=k in ("fall","retry","sail")
    letter=k in ("hand","legacy","held","transfer","other","slot")
    first_time=letter and k!="held"
    assert b.count("A barefoot ronin woman")==int(encounter)
    assert b.count("Got Tadanobu's Letters.")==int(first_time)
    assert int(last[9])==int(first[9])+int(first_time)
    if k=="fall":
        assert "[ROPE-INTERRUPT] Flee locked" in b and "skill=Flee macro" not in b and re.search(r"FORCE END\.+ 0",b)
        assert last[4]==first[4] and last[7]==first[7] and float(last[3])>10.
        assert "Defeated, she sits" not in b
    if k in ("retry","sail"):
        assert last[4][1:3]=="10" and last[7]=="244" and last[9]=="0"
        assert b.count("Defeated, she sits")==1 and b.count(d.REMIND)==1
        assert "[ROPE-GOAL] M222 40.375 7.180" in b
    if k in ("inland","back"):
        assert last[4][1:4]=="101" and last[4][6]=="1" and last[9]=="0"
        assert last[0]==("M495" if k=="inland" else "M222")
    if k in ("visit","absent"):
        assert first[4]==last[4] and int(last[9])==0
        assert b.count("Captain Kakita")==1 and "P101" not in first[5]
    if k in ("done","empty","old"):
        assert last[4]==first[4] and first[4][2]=="1" and first[7]==last[7]
        assert "D87 " not in b and b.count("[ROPE-CAM]")==0
    if k in ("request","repeat"):
        assert " D1 " in b and last[4][6]=="1" and last[7]=="242"
        assert b.count("A storm-open seam.")==int(k=="request")
        assert b.count("The inland path is through the gate")==int(k=="repeat")
        assert b.count("Keep looking.")==int(k=="repeat")
    if k in ("repair","order","leave","harbor"):
        assert last[0]==("M221" if k=="harbor" else "M222")
        assert last[4][7]=="1"
        assert b.count("Protection money, if you prefer")==int(k in ("leave","harbor"))
        # After the tide montage the quay must be visible even if we stay.
        from PIL import Image
        with Image.open(path/f"rope_{k}_end.png") as im:
            w,h=im.size
            lit=im.crop((w//4,h//4,3*w//4,3*h//4)).convert("L")
            assert sum(lit.histogram()[20:])>w*h//14
        assert first[4][3]=="0" and last[4][3]=="1"
        assert b.count("The shipwright tests the last seam")==1
        assert "[ROPE-BAG] 0 1 1 1" in b and "[ROPE-BAG] 0 0 0 0" in b
        assert last[7]==("228" if k=="order" else "244")
        if k=="repair":assert "[ROPE-GOAL] M222 37.500 7.500" in b
    if letter:
        assert first[4][1:3]=="10" and last[4][1:3]=="11" and first[4][3:]==last[4][3:]
        assert last[7]==("228" if k=="transfer" else "245") and " D87 " in b
        assert last[6].endswith("0") and "paying pirates" in b.lower()
        if k=="slot":assert first[5].endswith("7P101")
        if k=="other":assert first[10]=="8/3"
    expected=(["balance1150","ward890"] if encounter else [])+(["sit820"] if k in ("retry","sail") else [])
    if letter:expected=["rest760","sash760","sash1335","read1420"]
    assert re.findall(r"^\[ROPE-CAM\] (\w+) .*",b,re.M)==expected
    for tag in expected:
        assert f"[ROPE-CAM] {tag} 1 1" in b
        assert (path/f"rope_{k}_{tag}.png").is_file()


class TestMooring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room=json.loads((PROJ/"data/map.json").read_bytes())["M222"]
        cls.e=cls.room["event"]

    def test_two_steps(self):
        body=self.e["#3#"]["page"][0]["cmdblock"][0]
        self.assertEqual(body["reqs"],d.DUEL)
        self.assertEqual(self.e["#2#"]["reqs0"],[d.flag("G391",False)])
        c=body["cmdblocks"][0]
        self.assertEqual(c[9]["gid"],36)
        self.assertEqual(c[10]["reqs"],[d.flag("RESULT",1)])
        self.assertFalse(c[10]["cmdblocks"][0])
        retreat=c[10]["cmdblocks"][1]
        self.assertIn("37.5,10.7",retreat[0]["code"])
        self.assertEqual(retreat[-1],dict(cmd="cmd_ret"))
        self.assertEqual(c[11],d.setv("G390"))
        self.assertEqual(c[-1]["rvar"],244)
        self.assertEqual(c[-2]["text"],d.REMIND)
        self.assertNotIn("I144",str(c))
        self.assertNotIn("G392",str(c))

    def test_letter(self):
        a=self.e["#87#"]
        self.assertEqual(a["reqs0"],d.PENDING)
        p=a["page"][0]
        self.assertEqual(p["trigger"],1)
        c=p["cmdblock"]
        self.assertEqual((c[0],c[11]),(d.ROSTER,d.HELD))
        self.assertEqual(c[12]["reqs"],[d.flag("W",False)])
        prize=c[12]["cmdblocks"][0][0]
        self.assertEqual((prize["itemid"],prize["num"],prize["op"]),("I144",1,0))
        self.assertEqual(c[-2],d.setv("G391"))
        self.assertEqual(c[-1]["reqs"],[d.flag("G392")])
        self.assertEqual([b[-1]["rvar"] for b in c[-1]["cmdblocks"]],[228,245])

    def test_retained(self):
        import gen_maps as g
        prior=self.room
        for _ in range(2):
            fresh=g.cove_fort()[1].ev
            d.retain("M222",fresh,prior)
            m={"M222":{"event":fresh}}
            with tempfile.TemporaryDirectory() as t:
                (Path(t)/"plugin"/"rokugan").mkdir(parents=True)
                (Path(t)/"_objectives.json").write_bytes((Path(g.__file__).parent/"_objectives.json").read_bytes())
                with patch.object(g,"HERE",t),patch.object(g,"PROJ",t):
                    g.objective_pass(m)
            d.stage(m)
            import cove_posts
            cove_posts.stage(m)
            for n in (1,2,3,5,*range(81,88)):
                self.assertEqual(fresh[f"#{n}#"],self.e[f"#{n}#"])
            prior=m["M222"]

    def test_padded_cove(self):
        import gen_maps as g
        raw = g.cove_fort()[1].ev
        padded = g.make("M222")[1].ev
        for n in (1, 2, 3, 5):
            key = f"#{n}#"
            mixed = deepcopy(padded)
            mixed[key]["pos"] = raw[key]["pos"]
            with self.assertRaises(ValueError):
                d.retain("M222", mixed, self.room)
        for n in range(81, 88):
            with self.assertRaises(ValueError):
                d.retain("M222", dict(padded, **{f"#{n}#": {}}), self.room)
        d.retain("M222", padded, self.room)
        for n in (1, 2, 3, *range(81, 88)):
            self.assertEqual(padded[f"#{n}#"], self.e[f"#{n}#"])
        self.assertEqual(padded["#5#"]["pos"], self.e["#5#"]["pos"])

    def test_collisions(self):
        import gen_maps as g
        raw=g.cove_fort()[1].ev
        for n in range(81,88):
            with self.assertRaises(ValueError):
                d.retain("M222",dict(raw,**{f"#{n}#":{}}),self.room)
        for n in (1,2,3,5,*range(81,88)):
            old=deepcopy(self.room)
            old["event"][f"#{n}#"]["mdlid"]="EP000"
            with self.assertRaises(ValueError):
                d.retain("M222",deepcopy(raw),old)

    def test_shipwright(self):
        event=deepcopy(self.e["#1#"])
        d.shipwright(event)
        self.assertEqual(event,self.e["#1#"])
        block=event["page"][1]["cmdblock"]
        self.assertEqual(block[1:3],[d.code("::rpgstage.searchpush = 0;"),d.setv("G1761")])
        block.pop(1)
        d.shipwright(event)
        self.assertEqual(event,self.e["#1#"])
        block[2]=d.setv("G391")
        with self.assertRaises(ValueError):
            d.shipwright(event)

    def test_order(self):
        import cove_seam
        for page in cove_seam.original(self.room)["event"]["#1#"]["page"][3:5]:
            cmds=page["cmdblock"]
            i=cmds.index(d.setv("G392"))-1
            self.assertEqual(cmds[i-2:i],[dict(cmd="cmd_screenfxoff",sfxbits=7,time=900),d.wait(900)])
            self.assertTrue(cmds[i]["text"].startswith("The shipwright tests"))
            self.assertIn(d.setv("G392"),cmds)
            self.assertEqual([item["itemid"] for item in cmds if item.get("cmd")=="cmd_itemop"],["I575","I576","I577"])
            self.assertEqual([b[-1]["rvar"] for b in cmds[-2]["cmdblocks"]],[228,244])


if __name__=="__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Specify --engine or --verify and all, or one or more cases")
    for k in CASES if sys.argv[2]=="all" else sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
