"""Interrupt both shrine fights, leave through the cave, return and capture Katsuo."""
import json
import re
import sys
import unittest
import uuid
from copy import deepcopy
from pathlib import Path

import playbot
import squid_retreat as d
from test_garden_night import OUT, PROJ, SAVE

TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
CASES=("pledge refusal interrupted completed go return pact brothers").split()
BASE="G060=12,G300,G301,G321,G345,G347,G369,G371,G387,G388,G394,G395,G1227=33"


def route(k):
    def fresh(flags,steps):
        return ("M227",67.,24.),steps,"",True,12.,"",flags,["leave_shrine"]
    def replay(mid,seed,steps):
        return (mid,seed),steps,"1" if k=="go" else "",True,0.,"","",[]
    right=["hold right 1980"]
    if k=="pledge":return fresh("G396,G397,G398",right+["wait 26320"])
    if k=="refusal":return fresh("G396",right+["wait 26320"])
    if k=="interrupted":return fresh("G397,G414",["wait 1530",TRACE]+right+["wait 26320"])
    if k=="completed":return fresh("G396,G400,G401,G402,G412,G414,G415",right+["wait 3460"])
    if k=="go":
        return replay("M227","pledge",["goto 36 24 17500",TRACE,"hold left 1940",
                      "untilmap M226 29300","wait 9940"])
    if k=="return":
        return replay("M226","go",["goto 125 30 4700",TRACE,"hold right 415",
                      "untilmap M227 29300","wait 4500",TRACE,"goto 60 24 18700"])
    if k in ("pact","brothers"):
        intro=["goto 67 24 5600"] if k=="pact" else []
        return replay("M227","return" if k=="pact" else "refusal",
                      intro+[TRACE]+right+["untilmap M220 146000","wait 21600",TRACE,
                      "goto 86 20.3 4560","wait 400","goto 39 20.3 39900","wait 410",
                      "goto 39 21.7 5600","wait 900","face 39 24","wait 928",TRACE,
                      "hold z 76","until G403 49810","wait 3880"])
    raise ValueError(k)


def engine(k):
    name="squid_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("squid_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("squid_"+seed)/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead="P101",lv="82",party=party,
                 hidden=True,laptop=k in ('refusal','brothers','return'),quiet=True,fast=True,extra=args,secs=401)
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


def states(b):
    return re.findall(r"^\[SQUID\] (M\d+) ([\d.]+) ([\d.]+) (\d+) (\w+) (\d+) O(\d+)$",b,re.M)


def verify(k):
    path=OUT/("squid_"+k)
    b=(path/"log.txt").read_text(errors="replace")
    rows=states(b)
    first,last=rows[0],rows[-1]
    print(k," ".join(last),flush=True)
    assert "BOT finished" in b and (path/"state.bin").stat().st_size>1024
    assert "[WICKET-SAVE] "+last[0] in b and len(rows)>=2
    bad=re.findall(r"^.*(?:BOT jump|BOT STUCK|BOT detour|Exception in thread|BOT evalf .* threw|AN ERROR|NOT (?:set|reached)).*$",b,re.M)
    assert not bad,bad[:3]
    assert "(auto):" not in b
    where=route(k)[0]
    if len(where)==2:
        src=(OUT/("squid_"+where[1])/"log.txt").read_text(errors="replace")
        prev=states(src)[-1]
        assert "LOADSAVE done" in b and prev[0]==first[0]==where[0] and prev[3:]==first[3:],(prev,first)
    assert all(s[4]=="0P101" for s in rows)
    truce=first[3][1]=="1"
    won=k in ("brothers","pact")
    ret=k in ("pledge","refusal","interrupted")
    if ret or won:
        assert b.count("stat Katsuo the White Brother LV")>=1
        assert ("stat Ryohei the Eldest LV" in b)==(not truce)
        assert b.count("An albino in white robes")==1
        assert first[5]==("10" if truce else "11")
    else:
        assert "stat Katsuo the White Brother LV" not in b
    if ret:
        assert "[SQUID-INTERRUPT] Flee locked" in b and "skill=Flee macro" not in b and "FORCE END................ 0" in b
        assert last[0]=="M227" and last[5]==first[5] and last[3][3:]=="000000"
        assert 32<float(last[1])<34.60 and abs(float(last[2])-12)<.5
    if k=="completed":assert last[3]=="100111111" and last[5]=="00"
    if k=="go":assert last[0]=="M226"
    if k=="return":assert last[0]=="M227"
    assert first[3][:3]==last[3][:3]
    if won:
        # The magistrate arrives first. The screen and confession are
        # delivered only after walking west to Sanae and pressing Check.
        for stop in rows[-3:-1]:
            assert stop[0]=="M220" and stop[3][3:]=="110011" and stop[6]=="34",stop
        assert len(rows)>=5 and abs(float(rows[-2][1])-19.5)<.4
        assert last[0]=="M220" and last[3][3:]=="111011" and last[6]=="219"
        assert b.count("The order was the captain's head")==1 and b.count("Back at port.")==1
        assert ("And the brothers?" in b)==truce
    else:
        assert "The order was the captain's head" not in b and "Back at port." not in b
        assert first[3:5]==last[3:5] and last[6]=="33"


class RetreatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=json.loads((PROJ/"data/map.json").read_bytes())["M227"]
        import white_sash
        cls.p=white_sash.original(cls.m)["event"]["#5#"]["page"]

    def test_result(self):
        turns=self.p[0]["cmdblock"][0]["cmdblocks"][0]
        self.assertEqual(turns[0],d.setv("G414"))
        self.assertEqual(turns[8]["reqs"],[d.flag("G397")])
        self.assertEqual((turns[9],turns[11]),(d.setv("G400"),d.setv("G401")))
        for block,gid in zip(turns[8]["cmdblocks"],[38,39],strict=True):
            battle,check=block
            self.assertEqual((battle["gid"],battle["losefunc"]),(gid,0))
            self.assertEqual(check["reqs"],[d.flag("RESULT",1)])
            self.assertFalse(check["cmdblocks"][0])
            back=check["cmdblocks"][1]
            self.assertIn("33.55,12.",back[0]["code"])
            self.assertEqual(back[-2:],[d.setv("G414",False),dict(cmd="cmd_ret")])

    def test_prior_misses(self):
        room=self.p[1]
        self.assertEqual(room["trigger"],6)
        self.assertEqual(room["cmdblock"],[d.setv("G414",False)])
        self.assertEqual(room["reqs"],[d.flag(k,k=="G414") for k in ("G414","G400","G401","G415","G402")])

    def test_regeneration(self):
        import gen_maps
        world={"M227":{"event":gen_maps.squid_shrine_2()[1].ev}}
        d.stage(world)
        once=deepcopy(world)
        d.stage(world)
        self.assertEqual(world,once)
        self.assertEqual(world["M227"]["event"]["#5#"]["page"][1],self.p[1])


if __name__=="__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("--engine","--verify"):
        raise SystemExit("Specify --engine or --verify and all, or one or more cases")
    for k in CASES if sys.argv[2]=="all" else sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
