"""The Crane crossing, the Crab escort and the white cup."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE="G060=12,G300,G301,G321,G346,G347,G348,G371,G1227=24"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
REGULAR="P102,P103,P104"
FILLED=REGULAR+",P105,P106,P107,P123"
PAST="G377,G378,G351,G352,G358,G361,G1227=30"


def route(k):
    def start(mid,x,z,commands,flags="",answers="",party="",extras=None,hour=17.7):
        return (mid,x,z),commands,answers,True,hour,party,flags,extras or []
    chain=["hold right 830","until G377 59000","wait 4700",TRACE]
    if k=="four":return start("M212",25,20,chain,"G293=8,G294=3",party=REGULAR)
    if k=="eight":return start("M212",25,20,chain,"G368,G1363",party=FILLED)
    if k=="spent":return start("M212",25,20,chain,"G368,G1448=128",party=REGULAR+",P105,P106,P107,P124")
    if k=="called":return start("M212",25,20,chain,"G368,G1397=7,G1448=128",party=REGULAR+",P105,P106,P107,P124")
    if k=="last":return start("M212",25,20,chain,"G1343",party="P123,P102,P103,P105,P106,P107,P101")
    if k=="reset":return start("M212",25,20,["hold right 720","wait 1600","hold left 450","wait 1940",TRACE,"hold right 1520",*chain[1:]],party=REGULAR)
    if k in ("tracked","absent","later","wrong"):
        flags={"tracked":"G1244=8","absent":"G1160=2","later":"G378,G351","wrong":"G1227=26"}
        return start("M212",37,20,["hold right 370","wait 3800",TRACE],"G377,G1227=25,"+flags[k],party="" if k=="absent" else "P101")
    if k=="guest":return start("M212",25,20,chain,party="P100")
    if k=="solo":return start("M212",25,20,chain)
    if k=="noone":return start("M212",25,20,["hold right 1370","wait 2400",TRACE],"G1160=2")
    if k=="rear":return start("M212",25,20,chain,party="P102,P101")
    if k=="tide":return start("M210",156,32,["hold right 720","untilmap M212 30000","wait 4700",TRACE]+chain)
    if k=="shore":return ("M212","oldwest"),["hold right 1700",*chain[1:]],"",True,None,"","",[]
    if k in ("loan","ally","original"):
        source={"loan":"eight","ally":"four","original":"oldfull"}[k]
        return ("M212",source),["hold left 560","wait 1230","hold right 1300","wait 3500",TRACE],"",True,None,"","",[]
    raise ValueError(k)


def engine(k):
    name="shore_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("shore_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("shore_"+seed)/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead="P104" if k in ("rear","noone","last","tracked","absent","later","wrong")else"P101",lv="24",party=party,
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


class Crossing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tidal_letter as t
        cls.t=t
        cls.full=json.loads((PROJ/"data/map.json").read_bytes())
        cls.e=cls.full["M212"]["event"]
        cls.guard=cls.e["#3#"]["page"][0]["cmdblock"][0]
        cls.b=cls.guard["cmdblocks"][0]

    def test_touch_and_goal(self):
        g,b,t=self.guard,self.b,self.t
        self.assertEqual(g["reqs"],[t.flag("G377",False),t.flag("G347")])
        self.assertEqual(self.e["#3#"]["pos"][:3],[31,3,20])
        self.assertEqual(self.e["#3#"]["page"][0]["trigger"],5)
        self.assertEqual(b[0],t.CAPTAIN)
        self.assertEqual(b[1]["reqs"],[t.flag("W",False)])
        self.assertEqual(b[1]["cmdblocks"][0],[dict(cmd="cmd_ret")])
        self.assertIn('crossJoin( "P100")',b[2]["code"])
        self.assertIn('P100',b[4]["code"])
        self.assertEqual(b[6],t.setv("G377"))
        self.assertEqual(b[-1],t.setv("G376"))
        self.assertEqual((b[-2]["lvar"],b[-2]["rvar"]),("G1227",25))
        self.assertEqual((b[-4]["lvar"],b[-4]["rvar"]),("G1649",True))
        self.assertNotIn("G1659",str(self.guard))

    def test_actual_companion(self):
        b,t=self.b,self.t
        self.assertEqual(b[5]["reqs"],[t.flag("W")])
        n,g=b[5]["cmdblocks"]
        guest=t.code('W = "P100" in ::Rokugan.crossGuests();')
        self.assertEqual(n.count(guest),2)
        self.assertIn("borrowed court",n[n.index(guest)+1]["cmdblocks"][0][0]["text"])
        self.assertEqual(n[-3],t.setv("G1660"))
        self.assertEqual(n[-2],guest)
        self.assertEqual(n[-1]["reqs"],[t.flag("W")])
        self.assertIn("joins as a guest",n[-1]["cmdblocks"][0][0]["text"])
        self.assertNotIn("G1660",str(g))
        self.assertNotIn("Natsuko",str(g))
        self.assertIn("P123",str(g))
        self.assertNotIn("G368",str(g))
        self.assertIn("canAskGuest(7)",str(g))
        self.assertIn("partyCap()",str(g))
        self.assertNotIn("Goro",str(n))
        for crew,opener in ((n,"colleague"),(g,"guard")):
            tags=[c["code"] for c in crew if 'tidalBeat' in c.get('code','')]
            self.assertEqual(tags,[t.action(k)[0]["code"] for k in (opener,"pass","reply","cross","end")])
            self.assertFalse(any(c.get("cmd") in ("cmd_itemop","cmd_equip") for c in crew))

    def test_regenerate(self):
        import gen_maps
        from copy import deepcopy
        raw=gen_maps.land_bridge()[1].ev
        # apply_dialog_fixes corrects the source's lender to Kage and the acting
        # pass assigns moods later. Compare each input to its own full takes.
        def lines(rows):
            result=[]
            for c in rows:
                if c["cmd"]=="cmd_showmsg":result.append(json.dumps(c,sort_keys=True))
                for block in c.get("cmdblocks",[]):result.extend(lines(block))
            return sorted(result)
        for e in (raw,deepcopy(self.e)):
            before=deepcopy(e)
            first=None
            for _ in range(2):
                self.t.stage({"M212":{"event":e}})
                block=e["#3#"]["page"][0]["cmdblock"]
                self.assertEqual(lines(block),lines(before["#3#"]["page"][0]["cmdblock"]))
                self.assertEqual(block[0]["cmdblocks"][0][0],self.t.CAPTAIN)
                self.assertEqual(str(block).count("tidalBeat"),10)
                if first is None:first=deepcopy(e)
                else:self.assertEqual(e,first)
                for i,old in before.items():
                    if i!="#3#":self.assertEqual(e[i],old,i)
            self.assertEqual(e["#3#"]["pos"],before["#3#"]["pos"])
            e["#3#"]["page"][0]["cmdblock"][0]["reqs"]=[]
            with self.assertRaises(ValueError):
                self.t.stage({"M212":{"event":e}})

    def test_marker_fallback(self):
        marker=(PROJ/"plugin/rokugan/RokuganMarker.sk").read_text("utf8")
        self.assertEqual(marker.count(self.t.MARKER),1)
        self.assertLess(marker.index(self.t.MARKER),marker.index("if( !best) return null;"))
        self.assertIn('this.journalPartyHas("P101")',self.t.MARKER)
        self.assertIn('!::rpgvar["G378"]',self.t.MARKER)
        self.assertIn('::rpgvar["G1227"]==25',self.t.MARKER)

    def test_wardrobe_and_release(self):
        f=PROJ/"plugin/rokugan"
        script=(f/"RokuganTidal.sk").read_text(encoding="utf8")
        self.assertEqual((f/"plugin.sk").read_text(encoding="utf8").count("RokuganTidal.sk"),1)
        self.assertIn("RPGPlayer()",script)
        self.assertIn('RPGObject.create("A124")',script)
        self.assertNotIn(".setEquip(",script)
        self.assertIn('_setstopfunc("rt_tidal_end"',script)
        self.assertIn('q.owner!=mainevent',script)
        self.assertIn('q.owner=null;q.key=""',script)
        from human_fit import read
        for ext in ("pm","mdl","mot"):
            self.assertTrue(read("resource/native_environment/intertidal_letter."+ext))



def verify(k):
    path=OUT/("shore_"+k)
    s=(path/"log.txt").read_text(errors="replace")
    lines=[v for v in s.splitlines()if v.startswith(("[RT] MSG","[RT] crossover:","[TIDAL","[BRIDGE-"))]
    print(k,*lines,sep="\n",flush=True)
    assert "BOT finished" in s and not any(x in s for x in ("BOT jump","BOT detour","(auto)","EventRunner ERROR","Exception in thread"))
    states=[v for v in lines if v.startswith("[TIDAL] ")]
    last=states[-1]
    assert "M212" in last
    if k in ("tracked","absent","later","wrong"):
        assert "[BRIDGE-CAM]" not in s and "[TIDAL-GOAL] M219 " not in s
        assert (" O26 " if k=="wrong" else " O25 ") in last
        if k=="tracked":assert "[TIDAL-GOAL] M101 " in s
        if k=="absent":assert " B2 " in last and "P101" not in last
        if k=="later":assert " F1101" in last
        return
    if k=="noone":
        assert " F1000000000 " in last and "[BRIDGE-CAM]" not in s
        assert "B2 O24" in last and "joins as a guest" not in s
        return
    if k in ("original","ally","loan"):
        assert "[BRIDGE-CAM]" not in s and " O25 " in last and "joins as a guest" not in s
        assert " X0 " in last if k=="loan" else " X1 " in last
        return
    if k=="reset":
        assert "[TIDAL-STOP] 0 0 0 0" in s and s.count("crossover: P100 joins")==1
    goro=k in ("eight","last","called","spent")
    assert " O25 " in last
    expect="1100000001" if k=="last" else "1100000011" if goro else "1110000001"
    assert " F"+expect+" " in last
    if k not in ("shore","original"):assert "[TIDAL-GOAL] M219 11.500 5.500" in s
    assert s.count("already travelling with the party")==int(goro and k!="spent")
    assert s.count("a big Crab bodyguard on loan from Hiruma Kage")==int(k=="spent")
    assert s.count("Somebody always ends up in the fish pond.")==int(goro)
    assert s.count("esteemed Crab colleague")==int(not goro)
    assert s.count("the Wall sent the one it could spare.")==int(not goro and k!="guest")
    assert s.count("joins as a guest for this chapter.")==int(not goro and k!="guest")
    assert s.count("[BRIDGE-CAM] pass910")==1
    assert s.count("[BRIDGE-CAM] cross1270")==1
    assert " X0 " in last if goro or k=="guest" else " X1 " in last
    if k=="four":assert "0P1011P1022P1033P1044P100 " in last and " H8/3 " in last
    if k=="eight":assert "0P1011P1022P1033P1044P1055P1066P1077P123 " in last
    if k=="last":assert "0P1041P1232P1023P1034P1055P1066P1077P101 " in last
    if k in ("called","spent"):assert "0P1011P1022P1033P1044P1055P1066P1077P124 " in last
    contacts=re.findall(r"\[BRIDGE-FIT\] pass910 handF ([\d.]+) ([\d.]+) [^\n]*?footF [\d.]+ ([\d.]+)",s)
    assert len(contacts)==2
    one,two=([float(v) for v in row] for row in contacts)
    assert abs(one[0]-two[0])<.125 and abs(one[1]-two[1])<.052
    assert all(abs(v[2]-1.568)<.027 for v in (one,two))
    if k=="rear":assert "0P1041P1022P1013P100 " in last


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
