"""Bear the letter from Masanori. Use an isolated test directory."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE=("G060=12,G300,G301,G302,G303,G332,G333,G334,G335,G321,G346,G347,G352,G358,"
      "G361,G362,G385,G403,G417,G418,G419,G420,G422,G423,G425,G426,G1646,G1227=236,G607")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
ORDERS={"give":"0","refuse":"1","crew":"1","resident":"0","stack":"0"}
RECEIPTS={"son":"refuse","sign":"give","file":"crew","many":"stack","read":"resident","returned":"come"}
AFTER={"oldgive":"G429","oldkeep":"","dismissed":"G429,G1647,G430,G434,G1207"}


def route(k):
    start=("M903",17,11)
    lead,crew=("P104","P101") if k=="crew" else ("P104","") if k in ("apart","here","dismissed") else ("P101","")
    v=BASE
    answer=""
    entry=["warp M507 76 43.22","untilmap M507 36000","wait 1740",TRACE,"shot @name_table"]
    ask=["goto 81.5 40.5 10320","wait 610","face 81.5 42.5","wait 660",TRACE,"shot @name_close",
         "hold z 83","wait 16050",TRACE]
    if k in ORDERS:
        answer=ORDERS[k]
        if k=="crew":v+=",G424,G427"
        body=entry
        if k=="resident":
            start=("M507",76,43.22)
            body=["wait 1800",TRACE]
    elif k=="apart":
        v+=",G1160=2"
        body=entry
    elif k in ("here","tracked"):
        v+=",G428,G440"+(",G1160=2" if k=="here" else ",G1244=18")
        body=entry+(ask if k=="here" else [])
    elif k in RECEIPTS:
        start=("M507",RECEIPTS[k])
        answer="0" if k in ("file","sign")else "1"
        body=ask
    elif k in ("opened","saved","original"):
        start=("M507","earlier" if k=="original" else "file" if k=="opened"else"sign")
        body=["wait 4310",TRACE]
    elif k=="away":
        start=("M507","refuse")
        body=["goto 88 41 10350","wait 850","goto 91 46 7800","wait 470",
              "hold up 2110","untilmap M508 33000","wait 1840",TRACE]
    elif k=="come":
        start=("M508","away")
        body=["hold down 1730","untilmap M507 37000","wait 2750",TRACE]
    elif k in AFTER:
        v+=",G440,G428,G437"+(","+AFTER[k] if AFTER[k] else "")
        body=entry
    elif k in ("done","kept"):
        start=("M507","son" if k=="kept"else"many")
        body=["warp M507 76 43.22","wait 4760",TRACE]
    else:raise ValueError(k)
    return start,body,answer,v,lead,crew


def engine(k):
    name="scarlet_"+k
    start,body,choice,v,lead,crew=route(k)
    slot=None
    path=Path("tmp")/("red_"+uuid.uuid4().hex+".bin")
    pause=path.with_suffix(".pause")
    args=[name,"encinc 0","wicketsave "+path.as_posix()+" 1"]
    if k in ("file","sign"):args.append("redpause "+pause.as_posix())
    steps=["wait 6870",TRACE,"shot @name_entry",*body,"wait 1720",TRACE,"shot @name_end",SAVE,"wait 810"]
    if len(start)==2:
        dest,seed=start
        b=(OUT/("scarlet_"+seed)/("pause.bin" if k in ("opened","saved","original") else "state.bin")).read_bytes()
        assert len(b)>1024
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        mid,x,z,v,lead,crew="M903",17,11,"G000","P101",""
        steps[:0]=["untilmap "+dest+" 40000","wait 1810"]
        with slot.open("xb") as f:f.write(b)
    else:
        mid,x,z=start
        args+=["clock 13.1","money 40"]
        if k not in ("oldgive","dismissed"):args+=["item I147x99" if k=="stack" else "item I147x1"]
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name) for s in steps],
             vars_=v,choice=choice,lead=lead,lv="33",party=crew,
             hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=135)
        assert not late
        for file,target in [(path,"state.bin"),(pause,"pause.bin")][:2 if k in ("file","sign") else 1]:
            p=Path(playbot.TOOL)/file
            data=p.read_bytes()
            assert len(data)>1024
            (OUT/name/target).write_bytes(data)
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==b
            slot.unlink()
    verify(k)


def verify(k):
    s=(OUT/("scarlet_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[SEAL\] (.+)$",s,re.M)
    print(k,*rows,sep="\n",flush=True)
    assert len(rows)>=3 and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" E0 M1 " in x and " U0" in x for x in rows)
    def end(*expected):
        for word in expected:assert word in rows[-1],(word,rows[-1])
    assert s.count("A forbidden play. Rehearsed at night.")==int(k in ORDERS)
    assert s.count("That evening a Kakita servant") == int(k in ORDERS)
    assert s.count("He has never once written that to me.")==int(k in ("son","file","returned"))
    assert s.count("Objective: rest in your room in the guest pavilion.")==int(k in RECEIPTS or k in ("opened","saved","original"))
    if k in ORDERS:
        gave=ORDERS[k]=="0"
        end(" V101 "," G1110 " if gave else " G1100 "," I98 " if k=="stack" else " I0 " if gave else " I1 ",
            " O236 "," R1 "," F507 40.75 21.25 ")
        assert s.count("Take the red-sealed challenge from the servant.")==1
    if k in RECEIPTS:
        hand=k in ("sign","read","many")
        end(" V100 "," G1111 " if hand else " G1101 "," S0 O237 "," I98 " if k=="many" else " I0 " if hand else " I1 "," R0 ")
        assert sum(" D97 " in x for x in rows)>0
        assert s.count("[SEAL-CONTINUE]")==int(k in ("sign","file"))
    if k in ("opened","saved","original","done","kept"):
        end(" V100 "," G1111 " if k in ("saved","done") else " G1101 "," S0 O237 "," R0 ")
    if k in ("opened","saved","original"):assert "LOADSAVE done" in s
    if k in ("here","tracked","come"):
        end(" V101 "," G1100 "," I1 "," R1 ")
        if k=="tracked":end(" P18 ")
        if k=="here":assert s.count("Bring Rensei back to receive his father's challenge.")==1
    if k=="apart":end(" V110 "," G0000 "," I1 "," R0 ")
    if k in AFTER:end(" G1101 " if k=="oldkeep" else " G1111 "," I1 " if k=="oldkeep"else " I0 "," R0 ")
    if k=="away":end("M508 "," G1100 "," I1 ")

class RedSeal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import masanori_letter as g
        cls.g=g
        cls.events=json.loads((PROJ/"data/map.json").read_bytes())["M507"]["event"]

    def test_messenger(self):
        from copy import deepcopy
        original=self.g.original(self.events)
        room=deepcopy(self.events)
        room["#13#"]=original
        del room["#97#"]
        sample={"M507":{"event":room}}
        self.g.stage(sample)
        self.g.stage(sample)
        self.assertEqual(self.events,room)
        room["#97#"]["pos"][0]+=2
        with self.assertRaises(ValueError):self.g.stage(sample)

    def test_pause(self):
        from copy import deepcopy
        import checkpoint_objectives as cp
        e=deepcopy(self.events)
        note=e["#97#"]["page"][0]["cmdblock"]
        self.assertEqual(note.count(cp.marker(1237)),1)
        i=note.index(cp.marker(1237))
        self.assertEqual(note[i-1],self.g.setv("G437"))
        self.assertEqual(note[i+1]["cmd"],"cmd_choices")
        self.assertEqual(note[i+2],cp.marker(0))
        self.assertEqual(cp.continuation("M507",note[i+3:]),1237)
        # Re-make from an event before the checkpoint pass.
        del note[i+2],note[i]
        m={"M507":{"event":e}}
        self.assertEqual(cp.apply(m)[1237],"M507")
        self.assertEqual(e,self.events)
        self.assertEqual(cp.apply(m)[1237],"M507")
        self.assertEqual(e,self.events)

    def test_markers(self):
        from itertools import product
        names=("G1646","G440","G428","G429","G437","G1647","G430","G434","G1207","G1321")
        for bits in product((False,True),repeat=len(names)):
            history=dict(zip(names,bits))
            open_=bits[0] and not any(bits[1:9])
            pending=bits[1] and bits[2] and not any(bits[4:9])
            self.assertFalse(open_ and pending)
            for i,ok in ((13,open_),(97,pending)):
                mid,x,z,guard=self.g.markers(i)
                event=self.events[f"#{i}#"]
                page=event["page"][int(i==13)]
                self.assertEqual([x,z],[event["pos"][0]*.5,event["pos"][2]*.5])
                self.assertEqual(all(history[l]==r for l,op,r in guard),ok)
                self.assertEqual(all(history[t["lvar"]]==t["rvar"] for t in page["reqs"]),ok and (i==97 or bits[-1]))

    def test_items(self):
        from copy import deepcopy
        import crane_camp
        room=deepcopy(self.events)
        first=room["#13#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
        last=room["#97#"]["page"][0]["cmdblock"]
        self.assertEqual(first[:2],crane_camp.access())
        self.assertEqual(last[:2],crane_camp.access(self.g.AWAY))
        self.assertNotIn("cmd_itemop",str(last))
        self.assertEqual(first.count(self.g.setv("G428")),1)
        self.assertEqual(last.count(self.g.setv("G437")),1)
        choice,=[x for x in first if x["cmd"]=="cmd_choices"]
        for i,commands in enumerate(choice["cmdblocks"]):
            writes=[x for x in commands if x["cmd"]=="cmd_itemop"]
            self.assertEqual([(x["itemid"],x["num"],x["op"]) for x in writes],[("I147",1,1)] if i==0 else [])
            self.assertEqual(commands.count(self.g.setv("G429")),int(i==0))

if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
