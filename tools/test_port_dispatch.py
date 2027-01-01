"""Watch Shinken take credit once and carry the confession across the port."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE


ORIGINAL={2: '3f4bb79164f4edc5c621371ace138f54d9f9a118a47ba6bdd846fdb131956ad3', 3: '890ec2f51618b12671eae700eeabc1b9d664b3151230ba7561537edefbe650d1', 28: '9386aee418b3c58f6de23e286484695fda4ab9c274f97658bb5ef6d9f89dbd50', 29: 'b25f69c489326604f6c67411b1dfaf20b25f624548729a5b31ae0c5396f9977f'}
BASE = ("G060=12,G300,G301,G302,G303,G305,G307,G308,G309,G310,G311,G312,G313,G315,G316,G319=1,G320,G321,G329,G332,G333,G334,G335,G338,G339,G341,G343,G344,G345,G346,G347,G352,G354,G355,G356,G357,G358,G361,"
        "G362,G371,G377,G378,G379,G380,G381,G383,G384,G385,G386,G388,G389,G390,G391,G392,G393,G394,G395,G396,G399,"
        "G400,G413,G414,G1760,G1761,G1762,G1763,G1764,G1765,G1399=1,G1227=34")
TRACE = "evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
WALK = {"read":"fleet","done":"read","bare":"early","missing":"watch","shared":"rear"}
START = {"fleet","early","watch","rear","full","tessai","refuse","screen","history","tracked"}
OFFICE = {"missing","read","bare","shared","full","tessai","refuse","screen","history","older","kept","damaged","restore"}
STORED = {"fleet","early","watch","rear","tracked"}
DESK = ["face 39 24","wait 928",TRACE,"shot @name_west","hold z 76"]
READY = ["untilmap M220 30100","wait 4760",TRACE]


def engine(k):
    name="pier_"+k
    who,members,flags,answer="P101","",BASE,""
    x,z=39,21.7
    mid="M220"
    slot=None
    path=Path("tmp")/("dispatch_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0","wicketsave "+path.as_posix()+" 1"]
    if k in WALK:
        raw=(OUT/("pier_"+WALK[k])/"state.bin").read_bytes()
        assert len(raw)>1024
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not(folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        mid,x,z,flags="M903",17,11,"G000"
        with slot.open("xb")as f:f.write(raw)
        command=list(READY)
    else:
        if k in ("precedent","board","again","servant"):
            flags=flags.split(",G386")[0]+",G388,G389,G1227=33"
            if k=="servant":x=36
            if k in ("board","again"):flags+=",G1649"
        else:
            flags+=",G401"
            if k not in {"watch","refuse","stayed","tessai","covered","gone"}:flags+=",G1649"
            if k not in START and k not in ("shore","gone","alone"):
                flags+=",G415"
            if k in ("closed","covered"):flags+=",G402,G403,G1227=219"
            if k in ("damaged","history"):flags=flags.replace(",G385","")
            if k=="tracked":flags+=",G1256,G1257,G1244=102"
            if k in ("manual","restore"):flags+=",G1451,G1406,G1407,G1244=209"
            if k in ("fleet","rear","full","tessai","refuse","older","kept","away","alone","manual","tracked"):
                flags+=",G397"
            if k in ("fleet","watch","rear","full","tessai","screen","older","away","manual","tracked"):
                flags+=",G398"
                args+=["item I145x1"]
        if k in ("rear","alone","full","away","gone","stayed"):
            who="P104"
            if k=="rear":members="P101"
            elif k=="full":members="P107,P106,P105,P103,P102,P100,P101"
            elif k not in ("stayed","gone"):flags+=",G1160=2"
        if k in ("shore","stayed","closed","covered","gone","advice","manual"):
            x=36
        args+=["clock 14.5","money 48"]
        if k in START or k=="alone":
            mid,x,z="M903",17,11
            if k=="tessai":flags+=",G387"
            command=["wait 1455",TRACE,"warp M220 86 21.2"]
            if k=="full":command+=["until G415 45200","untilmap M220 29950","wait 550"]
            command+=[TRACE,"wait 3350",TRACE,"shot @name_pier"]
        else:
            command=["wait 7710",TRACE]
    if k in OFFICE|{"missing","away","again","board","precedent"}:
        if k in START or k in WALK:
            command+=["goto 86 20.3 4560","wait 400","goto 39 20.3 39900","wait 410",
                      "goto 39 21.7 5600","wait 900"]
        command+=DESK
        if k in OFFICE:command+=["until G403 49810","wait 3880",TRACE]
        else:command+=["wait 7605",TRACE]
        if k in ("again","precedent"):
            command+=DESK+["wait 3980",TRACE]
    if k in ("shore","stayed","closed","covered","gone","advice","manual"):
        command+=["face 36 24","wait 930",TRACE,"hold z 78","wait 4610",TRACE]
    if k=="servant":
        command+=["face 36 24","wait 871",TRACE,"hold z 75","wait 3910",TRACE]
    command+=["wait 1220",TRACE,"shot @name_end",SAVE,"wait 830"]
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name)for s in command],
                vars_=flags,choice=answer,lead=who,party=members,lv="65",
                hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=196)
        assert not late
        p=Path(playbot.TOOL)/path
        assert p.is_file()
        b=p.read_bytes()
        assert len(b)>1024
        (OUT/name/"state.bin").write_bytes(b)
        p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==raw
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("pier_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[PORT\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>1 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|Exception in thread|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" E0 M1 U0 "in row for row in rows)
    def end(*items):
        for t in items:assert t in rows[-1],(t,rows[-1])
    end("M220 ")
    if k in WALK:assert "LOADSAVE done"in s
    assert s.count("Back at port. Lady Sanae is waiting on the pier")==int(k in START)
    assert s.count("Thanks to my diligence!")==int(k in START)
    assert s.count("She reads Tadanobu's letters.")==int(k in OFFICE)
    assert s.count("Objective: Kyuden Doji, by sea.")==int(k in OFFICE)
    assert s.count("new creatures have moved into Cove Fort")==int(k in OFFICE)
    if k in START:
        before=next(i for i in rows if i.startswith("M220 "))
        assert " G1100 "in before and " W0 O34 "in before
        assert " I"+before.split(" S")[1][1]+" "in before
        if k not in ("rear","full","tracked"):
            assert " F220 19.50 12.00 "in before
        for t in ("fleet705","credit635","reply308" if k=="full" else "reply476","home1224"):
            assert s.count("[PORT-ACT] "+t+" trav_rensei")==1
        assert s.count("[PORT-ACT] fleet705 side_sanae")==1
    if k in OFFICE:
        assert any(" D3 " in i for i in rows)
        end(" G1111 "," W0 O219 I0 ")
        screen=int(rows[-1].split(" S")[1][1])
        brothers=int(rows[-1].split(" S")[1][0])
        assert s.count("In the hold, my lady.")==screen
        assert s.count("Still on that island, my lady.")==1-screen
        assert s.count("And the brothers?")==brothers
        for t in ("letters665","study602","confess412","surprise354","screen773"if screen else "empty546"):
            assert s.count("[PORT-ACT] "+t+" trav_rensei")==1
        if k=="full":end(" C0P1041P1072P1063P1054P1035P1026P1007P101 ")
        if k=="shared":end(" C0P1041P101 ")
    if k in STORED:end(" G1100 "," W0 O34 ")
    if k=="tracked":end(" T102"," F210 28.00 10.00 ")
    if k=="manual":end(" T209"," F220 19.50 12.00 ")
    if k=="restore":
        assert " T209"in rows[0] and " F220 19.50 12.00 "in rows[0]
        end(" T209"," F505 29.00 11.00 ")
    if k in ("away","alone","stayed","gone"):
        end(" C0P104 "," O34 ")
        if k=="away":end(" G1100 "," I1 ")
        if k in ("stayed","away","gone"):assert s.count("Bring Kakita Rensei to speak to Lady Sanae.")==1
        if k in ("gone","alone"):end(" G1000 ")
    if k=="done":end(" G1111 "," O219 I0 ")
    if k in ("advice","manual"):
        end(" G1100 "," D2 ")
        assert s.count("Take Tadanobu's letters to Lady Sanae")==1
    if k=="shore":
        end(" G1000 "," D2 ")
        assert s.count("The magistrate is on the east pier.")==1
    if k in ("closed","covered"):
        end(" G1111 "," O219 ")
        assert s.count("You brought Katsuo back alive")==1
    if k=="servant":
        end(" G0000 "," W0 O33 ")
        assert " D2 " in rows[1]
        assert s.count("My lady expects a head, Kakita-sama.")==1
        assert "The pirate captain's head, Rensei-san." not in s
    if k in ("precedent","board","again"):
        end(" G0000 "," W0 O33 ")
        assert "My lady expects a head, Kakita-sama." not in s
        assert s.count("Lady Sanae comes aboard.")==int(k!="precedent")
        assert s.count("The pirate captain's head, Rensei-san.")=={"precedent":2,"again":1,"board":0}[k]


class PortDispatch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.port=json.loads((PROJ/"data/map.json").read_bytes())["M220"]["event"]
        # Reconstruct the original assignment at the servant. The
        # invitation, pending and reminder pages remain independently tested.
        import white_squid_port
        cls.port["#2#"]=white_squid_port.original(cls.port,2)
        cls.desk=cls.port["#2#"]["page"]
        cls.lady=cls.port["#3#"]["page"]
        cls.pier=cls.port["#29#"]["page"][1]

    def test_legacy(self):
        import port_dispatch as q
        import hashlib
        import port_boarding
        dock=port_boarding.original({"event":self.port},"M220")["event"]
        office=dock["#3#"]
        desk=dock["#2#"]
        dockside=dock["#29#"]["page"][1]
        self.assertEqual(desk["page"].pop()["reqs"],q.HERE)
        scripts=office["page"].pop()["cmdblock"]
        self.assertEqual(desk["page"][1]["reqs"].pop(),q.flag("G401",False))
        office["reqs0"]=[q.flag("G385"),q.flag("G402",False)]
        office["page"][0]["reqs"]=None
        office["page"][1]["reqs"]=[q.flag("G1649")]
        for p in office["page"]:
            self.assertEqual(p["cmdblock"].pop(),q.CLEAR)
        self.assertEqual(scripts[:4],[*q.access(q.BRING),q.CLEAR,q.setv("G1649",False)])
        dispatch=dockside["cmdblock"][0]
        dockside["reqs"]=deepcopy(dispatch["reqs"])
        def authentic(body):
            result=[]
            for c in body:
                if c.get("code","").startswith("::Rokugan.pierBeat") or c["cmd"]=="cmd_wait" or c==q.CLEAR:
                    continue
                if c["cmd"]=="cmd_if":
                    c["cmdblocks"]=[authentic(block)for block in c["cmdblocks"]]
                result.append(c)
            return result
        original=dispatch["cmdblocks"][0]
        self.assertEqual(original[-2]["text"],q.ROOM)
        original[:]=authentic(original[:-2])+authentic(scripts[4:])
        for number,digest in ORIGINAL.items():
            e=dock[f"#{number}#"]
            self.assertEqual(hashlib.sha256(json.dumps(e,sort_keys=True).encode()).hexdigest(),digest)
        q.stage({"M220":{"event":dock}})
        port_boarding.stage({"M220":{"event":dock}})
        self.assertEqual(dock,self.port)
        q.stage({"M220":{"event":dock}})
        port_boarding.stage({"M220":{"event":dock}})
        self.assertEqual(dock,self.port)

    def test_returns(self):
        import port_dispatch as q
        import itertools
        flags="G385 G401 G415 G402 G403 G1649 G1321".split()
        def passes(r):
            return all(c["op"]=="==" and s[c["lvar"]]==c["rvar"]for c in r or [])
        def selected(x):
            return next((i for i in reversed(range(len(x))) if passes(x[i]["reqs"])),None)
        for bits in itertools.product((False,True),repeat=len(flags)):
            s=dict(zip(flags,bits))
            old,arrived,seen,done,sailed,wait,present=bits
            self.assertEqual(passes(self.pier["reqs"]),arrived and not seen and not done and not sailed and present)
            self.assertEqual(passes(self.lady[2]["reqs"]),arrived and seen and not done and not sailed)
            self.assertEqual(passes(self.desk[3]["reqs"]),arrived and not done and not sailed)
            if arrived and not done and not sailed:
                self.assertEqual(selected(self.desk),3)
                self.assertEqual(selected(self.lady),2 if seen else None)
            if old and not arrived and not done:
                self.assertEqual(selected(self.lady),1 if wait else 0)
        early=self.pier["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(early[0],q.setv("G415"))
        self.assertNotIn("I145",str(early))
        self.assertNotIn("G403",str(early))
        tail=self.lady[2]["cmdblock"]
        self.assertEqual(tail.count(q.setv("G402")),1)
        self.assertEqual(tail.count(q.setv("G403")),1)
        self.assertEqual(sum(t.get("lvar")=="G1227" and t["rvar"]==219 for t in tail),1)
        screen,= [t for t in tail if t.get("reqs")==[q.flag("G398")]]
        self.assertEqual(screen["cmdblocks"][0][-1]["itemid"],"I145")
        self.assertNotIn("I145",str(screen["cmdblocks"][1]))
        self.assertEqual(self.port["#28#"]["reqs0"],[q.flag("G401"),q.flag("G402",False)])

    def test_generator(self):
        import gen_maps as gm
        import port_dispatch as q
        room={"M220":{"event":gm.crane_port()[1].ev}}
        q.stage(room)
        q.stage(room)
        send=room["M220"]["event"]
        self.assertEqual(send["#3#"]["page"][1]["reqs"],q.RECALL)
        self.assertEqual(send["#3#"]["page"][2]["reqs"],q.DELIVER)
        self.assertEqual(send["#29#"]["page"][1]["reqs"],self.pier["reqs"])


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
