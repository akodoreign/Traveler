"""Tamotsu's road. Run --engine LABEL CASE... or --verify on retained logs."""
from pathlib import Path
from contextlib import contextmanager
from copy import deepcopy
from itertools import permutations
import json
import operator
import re
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"_art/preview/bot"
TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
EARLY="G967,G968,G1227=133"
TWO="G972,G973,G986,G988,G975=2,G1227=137"
THREE="G972,G973,G974,G986,G987,G988,G975=3,G1227=138"
STATES={"camp":EARLY,"one":EARLY+",G972,G988,G975=1","partial":"G967,G968,"+TWO,"dinner":"G967,G968,"+THREE,
        "late":"G967,G968,"+THREE.replace("=138","=134")+",G978"}
STATES["visited"]=STATES["late"]+",G977"
STATES["tracked"]=STATES["late"]+",G1244=249,G1544"
STATES["legacy"]=STATES["late"].replace("=134","=136")+",G969,G971,G989"
OFFERS={"camp":136,"one":136,"partial":137,"dinner":138,"late":134,"visited":134,"tracked":134,"legacy":136}
MARKERS={"partial":"M395","dinner":"M388","late":"M396","visited":"M396","tracked":"M642","legacy":"M396"}
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
BOARD="Review the grievances on the case board in the Welcome Road inn."


def execute(rows,state):
    """Run the actual conditionals, proving each grievance on first offer."""
    for row in rows:
        cmd=row["cmd"]
        if cmd=="cmd_compute":
            name=row["lvar"]
            if row["op"]=="+=":state[name]=state.get(name,0)+row["rvar"]
            else:
                assert row["op"]=="="
                state[name]=row["rvar"]
        elif cmd=="cmd_if":
            ops={"<":operator.lt,"==":operator.eq,">=":operator.ge}
            yes=all(ops[r["op"]](state.get(r["lvar"],0),r["rvar"]) for r in row["reqs"])
            if yes or len(row["cmdblocks"])>1:
                yield from execute(row["cmdblocks"][0 if yes else 1],state)
        elif cmd=="cmd_choices":
            yield from execute(row["cmdblocks"][0],state)
        elif cmd=="cmd_showmsg":yield row["text"]


class Camp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rooms=json.loads((PROJECT/"data/map.json").read_text(encoding="utf8"))
        cls.rooms={mid:rooms[mid] for mid in ("M389","M604","M392","M393")}

    def test_rebuild(self):
        import gen_maps as gm
        import unicorn_road as road
        raw={"event":gm.make("M389")[1].ev}
        for room in (raw,road.original(self.rooms["M389"],"M389")):
            maps={"M389":deepcopy(room)}
            road.stage(maps)
            once=deepcopy(maps)
            road.stage(maps)
            self.assertEqual(maps,once)
            self.assertEqual(json.dumps(road.original(maps["M389"],"M389")),json.dumps(room))
        self.assertEqual(maps["M389"],self.rooms["M389"])
        fight,=[x for x in self.camp() if x["cmd"]=="cmd_battle1"]
        self.assertEqual((fight["mapid"],fight["gid"],fight["losefunc"]),("M001",122,0))
        self.assertEqual([r["lvar"] for r in self.camp()[-3:-1]],["G971","G989"])

    def camp(self):
        return self.rooms["M389"]["event"]["#2#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]

    def test_objectives(self):
        import gen_maps as gm
        import unicorn_road as road
        registry=ROOT/"tools/_objectives.json"
        objectives=json.loads(registry.read_text(encoding="utf8"))
        self.assertEqual((len(objectives),objectives[135]),(436,BOARD))
        def parse(p):
            return [json.loads(s) for s in re.findall(r'^\t(".*"),$',p.read_text(encoding="utf8"),re.M)]
        rel=Path("plugin/rokugan/RokuganObjectives.sk")
        self.assertEqual(parse(PROJECT/rel),objectives)
        raw={"M389":{"event":gm.make("M389")[1].ev}}
        road.stage(raw)
        with tempfile.TemporaryDirectory() as d, patch.object(gm,"HERE",d),patch.object(gm,"PROJ",d):
            (Path(d)/rel).parent.mkdir(parents=True)
            (Path(d)/registry.name).write_bytes(registry.read_bytes())
            for _ in range(2):
                gm.objective_pass(raw)
                self.assertEqual(parse(Path(d)/rel),objectives)
                self.assertEqual(json.loads((Path(d)/registry.name).read_text(encoding="utf8")),objectives)
                actual=raw["M389"]["event"]["#2#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
                self.assertEqual(actual[-1],self.camp()[-1])

    def test_all_orders(self):
        import unicorn_road as road
        for order in permutations((("M604","#9#"),("M392","#2#"),("M393","#2#"))):
            for moment in range(4):
                state={"G1227":133,"MONEY":600}
                for i in range(4):
                    if i==moment:
                        spoken=list(execute(self.camp()[-1:],state))
                        self.assertEqual(spoken,[road.BOARD["text"]] if not i else [])
                        self.assertEqual(state["G1227"],(136,136,137,138)[i])
                    if i==3:break
                    mid,eid=order[i]
                    pages=self.rooms[mid]["event"][eid]["page"]
                    list(execute(pages[0]["cmdblock"],state))
                    self.assertEqual(state["G975"],i+1)
                    self.assertTrue(all(state[r["lvar"]]==r["rvar"] for r in pages[1]["reqs"]))
                    saved=state.copy()
                    list(execute(pages[1]["cmdblock"],state))
                    self.assertEqual(state,saved)
                self.assertEqual(state["G1227"],138)
                self.assertTrue(all(state[f"G{n}"] for n in (972,973,974,986,987,988)))
                state["G1227"]=134
                self.assertEqual(list(execute(self.camp()[-1:],state)),[])
                self.assertEqual(state["G1227"],134)


def arrive(mid,ms=56000):
    return [f"untilmap M{mid} {ms}","wait 1731",TRACE]


@contextmanager
def unused_slot(folder,data):
    """Reserve a test-only high slot, never replacing an existing file."""
    for index in range(90,97):
        slot=folder/f"save{index:03d}.bin"
        try:
            with slot.open("xb") as fh:
                fh.write(data)
                fh.flush()
                mine=slot.stat()
        except FileExistsError:
            continue
        try:
            yield index
        finally:
            if not slot.exists() or not mine.st_ino or not slot.stat().st_ino==mine.st_ino or slot.read_bytes()!=data:
                raise RuntimeError(f"Test slot ownership changed, leaving {slot} untouched")
            slot.unlink()
        return
    raise RuntimeError("No free test slot (90–96)")


def launch(tag,case):
    import playbot
    start=("M903",27,22)
    opts=dict(lead="P106",party="P140",lv="17",extra=[tag,"encinc 0","clock 11.5"])
    if case.startswith("load_"):
        source,kind=tag.split("_load_")
        data=(OUT/f"{source}_{kind}"/"state.bin").read_bytes()
        assert len(data)>1024
        seq=[*arrive(389),"wait 1353",TRACE,"shot "+tag+"_end","wait 404"]
        with unused_slot(Path(playbot.TOOL)/"savedata",data) as slot:
            _,late=playbot._launch(tag,*start,seq,vars_="G000",hidden=True,
                        quiet=True,laptop=True,fast=True,secs=99,
                        extra=[tag,f"loadsave {slot}","encinc 0"])
            assert not late
        return
    tmp=None
    if case=="begin":
        start=("M099",38,7)
        opts=dict(lv="1",extra=[tag,"encinc 0","clock 11.5"])
        flags,choice="G000","0,6,1"
        seq=["until G968 65000",*arrive(388),"warp M388 6 16","wait 2540",
             "hold down 878",*arrive(387)]
    else:
        flags=STATES[case]
        choice="0,0" if case=="camp" else "1"
        tmp=Path("tmp")/("ide_"+uuid4().hex+".bin")
        opts["extra"].append("ideprofile "+tmp.as_posix()+" M389 G971")
        seq=["wait 3673","warp M389 24 19","wait 3823",TRACE,"hold right 1021"]
        if case!="legacy":seq+=["until G971 125000"]
        seq+=arrive(389)
    seq+=["shot "+tag+"_end","wait 491"]
    _,late=playbot._launch(tag,*start,seq,vars_=flags,choice=choice,hidden=True,
                           quiet=True,laptop=True,fast=True,secs=204,**opts)
    assert not late
    if tmp:
        packet=Path(playbot.TOOL)/tmp
        data=packet.read_bytes()
        assert len(data)>1024
        (OUT/tag/"state.bin").write_bytes(data)
        packet.unlink()


def verify(tag,case):
    folder=OUT/tag
    log=(folder/"log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|NOT set|compile error|STUCK",log)
    rows=[line for line in log.splitlines() if line.startswith("[IDE]")]
    assert rows and " V1 " in rows[-1],rows
    print(tag,*rows,sep="\n",flush=True)
    if case=="begin":
        assert "road begins: P106" in log and "Got 500 zeni." in log
        assert len(rows)==2 and "M388" in rows[0] and "M387" in rows[1]
        assert all("O133 " in row and "TP106,P140 " in row for row in rows)
    else:
        reload=case.startswith("load_")
        case=case.removeprefix("load_")
        battle=not reload and case!="legacy"
        assert ("VICTORY!!" in log)==battle and "971" in rows[-1].split(" F")[-1]
        assert len(rows)==2 and all("TP106,P140 " in r for r in rows)
        assert f" O{OFFERS[case]} " in rows[-1],rows[-1]
        if case in MARKERS:assert f" M{MARKERS[case]} " in rows[-1],rows[-1]
        assert log.count("Three grievances are open.")==int(battle and case=="camp")
        if OFFERS[case]==136:
            line="Yotomo, the pigeon breeders' village. North off the valley road." if case=="legacy" else BOARD
            assert log.count("[IDE-O136] "+line+" | "+line)==sum(" O136 " in s for s in rows)
        if case=="tracked":
            assert log.count("[IDE-TRACK] M642 M396")==2
        if case=="legacy" and reload:
            points={label:(leader,mid) for label,leader,mid in re.findall(
                    r"^\[IDE-GOAL\] (\w+) (P\d+) (\S+)",log,re.M)}
            for key,mid in (("village","M396"),("cave","M397"),("tower","M398"),
                            ("ruling","M388"),("restored","M396")):
                assert points[key]==("P106",mid),points
            assert points["leave"][0]=="P105" and points["leave"][1]!="M388",points
            assert points["ended"][0]=="P106" and points["ended"][1]!="M388",points
        if reload:
            # Loading begins on the bootstrap map. Compare the arriving party
            # and every observed field to the actual pre-save snapshot.
            assert "LOADSAVE done on " in log and "ARRIVE M389" in log
            source=(OUT/tag.replace("_load_","_")/"log.txt").read_text(errors="replace")
            assert source.count("[IDE-SAVE] M389")==1
            before=[s for s in source.split("[IDE-SAVE]")[0].splitlines() if s.startswith("[IDE]")]
            assert rows==[before[-1]]*2, (rows,before)
        if battle and case=="camp":
            assert "970" in rows[-1].split(" F")[-1] and " R0 " in rows[-1]
            assert log.count("Got Rice Ball x10.")==1


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--verify"]):
        for case in sys.argv[3:]:
            tag=f"ide_{sys.argv[2]}_{case}"
            if sys.argv[1]=="--engine":launch(tag,case)
            verify(tag,case)
    else:unittest.main()
