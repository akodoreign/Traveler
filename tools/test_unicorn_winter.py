"""Visit the shared tribunal with the other traveler’s road already walked."""
from pathlib import Path
from itertools import product
import json
import re
import sys
import unittest
from test_unicorn_road import OUT, PROJECT, execute

TRACE="evalf "+str(Path(__file__).with_suffix(".sk").resolve())
IDE="G967,G968,G975=3,G982"
SOSHI="G909,G918"
AFTER_SOSHI=IDE+","+SOSHI+",G919,G925,G936,G1239"
AFTER_IDE=SOSHI+",G968,G982,G990,G994,G1240"


def ask(mid,x,z):
    return [f"warp M{mid} {x} {z-2.05:.2f}","wait 8032",f"face {x} {z}","wait 901",TRACE,
            "tap z","wait 2174",f"untilmap M{mid} 46000","wait 1062",TRACE]


def launch(tag,case):
    import playbot
    scorpion=case in ("soshi","costume","soshi_news","soshi_witness")
    flags=(AFTER_IDE if scorpion else AFTER_SOSHI)
    lead,party=("P105","P138") if scorpion else ("P106","P140,P138")
    choice="2"
    seq=["wait 3427"]
    if case in ("arrival","ordinary","soshi"):
        if case=="ordinary":flags=IDE
        flags+=",G920,G921,G922,G924=3,G926,G927,G929,G932,G933"
        if scorpion:
            # Mitsue's reset happens on the valley road before the hearing.
            flags=flags.replace(",G918","")
            seq+=["warp M368 37 20","until G918 27000","untilmap M368 30000","wait 1414",TRACE,
                  "warp M368 146 25","wait 1820","hold right 1051","untilmap M369 29000","wait 1756",TRACE]
        seq+=["warp M370 25 16","untilmap M370 37000","wait 2653",TRACE,
              "warp M370 6 16","wait 2232","hold down 879","untilmap M369 43000",
              "wait 3044",TRACE,"shot "+tag+"_town"]
    elif case=="costume":
        flags+=",G919";choice="1"
        seq+=ask(369,50,24)
    elif case in ("witness","fire","soshi_witness"):
        flags+=",G919" if scorpion else ",G990"
        seq+=ask(371,48,23) if case=="fire" else ask(372,64,22)
    elif case in ("proof","salvage"):
        flags+=",G990,G921,G992,G923,G997,G924=2"
        if case=="salvage":flags+=",G926,G1227=121"
        seq+=ask(372,64,22)+["warp M369 64 20","untilmap M369 26000","wait 3119",TRACE]
        seq+=["warp M369 64 20","untilmap M369 26000","wait 2496",TRACE]
    elif case in ("stale","advanced","soshi_news","east"):
        if case=="soshi_news":
            flags+=",G919,G920,G921,G922,G924=3,G991"
            choice="1"
            seq+=["warp M371 78 20","until G925 30000","untilmap M371 38000","wait 2341",
                  "warp M371 82 20","wait 2112","hold down 621","untilmap M369 31000",
                  "wait 2253","warp M369 65 20","until G926 22000","untilmap M369 23000","wait 1974"]
        else:
            flags+=",G990,G926,G1227=121"
            if case!="east":flags+=",G924=0"
            if case=="advanced":flags+=",G927"
            if case=="east":flags+=",G920,G921,G922,G924=3,G991"
        seq+=["warp M369 128 20","wait 8172","untilmap M369 26000","wait 1183",TRACE,
              "hold right 1084","wait 1851","untilmap M369 26000","wait 875",TRACE,
              "warp M369 159 20","wait 1653","hold right 1081"]
        if case!="stale":seq+=["untilmap M374 23000"]
        seq+=["wait 2568",TRACE]
    else:raise ValueError(case)
    _,late=playbot._launch(tag,"M903",27,22,seq+["wait 558"],lead=lead,party=party,lv="26",
                           vars_=flags,choice=choice,hidden=True,quiet=True,fast=case!="witness",laptop=True,
                           secs=118,extra=[tag,"encinc 0","clock 12"]+(["hear"] if case=="witness" else []))
    assert not late


def verify(tag,case):
    log=(OUT/tag/"log.txt").read_text(errors="replace")
    rows=[s for s in log.splitlines() if s.startswith("[WINTER]")]
    print(tag,*rows,sep="\n",flush=True)
    assert "BOT finished" in log and not re.search(
        r"AN ERROR|EventRunner ERROR|Exception in thread|BOT evalf .* threw|NOT reached|NOT set|compile error|STUCK",log)
    assert rows and all(" V1 " in s for s in rows)
    if case in ("arrival","ordinary","soshi"):
        if case=="soshi":
            assert ["M368","M369"]==[s.split()[1] for s in rows[:2]]
            assert all(" C0 " in s for s in rows[:2])
            rows=rows[2:]
        assert len(rows)==2 and " M370 " in rows[0] and " M369 " in rows[1]
        crew="P105,P138,P106" if case=="soshi" else "P106,P140,P138,P105"
        assert all(s.endswith(" T"+crew) and " C0 O122 " in s for s in rows)
        assert all(s.split(" F")[1][4:9]=="00000" for s in rows)
    elif case=="fire":
        assert " D5 " in rows[0] and "officers round a fire" in log
        assert "Eavesdrop (70%)" not in log and "CHOICE 2: Leave" not in log
    elif case=="costume":
        assert " D13 " in rows[0] and "Masks! Fans!" in log
        assert "costume trunk with a split lid" not in log
    elif case=="soshi_witness":
        assert " D2 " in rows[0] and " C1 " in rows[1]
        assert "Both halves of it." not in log and "I'll write it as it happened. Nothing more." in log
    elif case in ("proof","witness","salvage"):
        assert " D2 " in rows[0] and "Get off them." in log and "Both halves of it." in log
        assert "I'll write it as it happened. Nothing more." not in log
        if case!="witness":
            assert " C3 " in rows[1] and rows[-1].split(" F")[1][8:10]=="11"
            assert log.count("General Furayaru. One less witness.")==1
            assert all(" C3 O121 " in s for s in rows[2:])
        else:
            assert " C1 " in rows[1]
            assert "Write it as it happened. Nobody else will." not in log
            from pack_voices import key
            tree=json.loads((PROJECT/"data/map.json").read_bytes())
            page=tree["M372"]["event"]["#2#"]["page"][0]
            q=page["cmdblock"][0]["cmdblocks"][1][0]["cmdblocks"][0]
            clips=[str(key(c["name"],c["text"])) for c in q if c["cmd"]=="cmd_showmsg"]
            assert len(clips)==6
            assert re.findall(r"HEAR SAY (-?\d+)",log)==clips
            assert re.findall(r"HEAR END (-?\d+)",log)==clips
            assert "HEAR CUT" not in log
    elif case in ("stale","advanced","soshi_news","east"):
        assert len(rows)==3
        assert "General Furayaru. One less witness." not in log
        assert log.count("Back in Buried Leaves. Akodo Rin has been quiet since the Soshi camp.")==int(case=="soshi_news")
        if case=="soshi_news":
            assert log.count("Got General Furayaru's Letter.")==1
            assert "CHOICE 1: Not yet." in log
        if case=="stale":
            assert "The tribunal comes first." in log
            assert all(" M369 " in s and " C0 O122 " in s and s.split(" F")[1][8:11]=="000" for s in rows)
        else:
            assert "The tribunal comes first." not in log
            assert " M374 " in rows[-1] and all(s.split(" F")[1][8]=="1" for s in rows)


class Gates(unittest.TestCase):
    def test_tribunal_history(self):
        events=json.loads((PROJECT/"data/map.json").read_bytes())["M369"]["event"]
        rin,news,repair=(events[f"#{eid}#"]["page"][idx]["cmdblock"] for eid,idx in
                         [(10,1),(11,1),(11,2)])
        for tamotsu,heard,letter,gate,past,count in product((False,True),repeat=6):
            for proofs in ((3,4) if count else (0,1,2)):
                for objective in (121,137):
                    state=dict(G967=tamotsu,G990=True,G991=heard,G925=letter,G926=gate,
                               G927=past,G924=proofs,G1227=objective)
                    stolen=tamotsu and not heard and letter and gate and not past and proofs<3
                    self.assertFalse(list(execute(repair,state)))
                    self.assertEqual(state["G926"],gate and not stolen)
                    self.assertEqual(state["G1227"],122 if stolen and objective==121 else objective)
                    scene=list(execute(rin+news,state))
                    name=any("General Furayaru" in s for s in scene)
                    following=any("since the Soshi camp" in s for s in scene)
                    self.assertEqual(name,tamotsu and not heard and not past and proofs>=3)
                    self.assertEqual(following,not tamotsu and letter and not gate)
                    self.assertEqual(state["G925"],letter)
                    self.assertEqual(state["G991"],heard or name)
                    self.assertEqual(state["G926"],(gate and not stolen) or name or following)
                    self.assertFalse(list(execute(repair+rin+news,state)))

    def test_winter_requirements(self):
        import gen_maps as gm
        live=json.loads((Path(gm.PROJ)/"data/map.json").read_bytes())
        for mid,ids in {"M369":(10,11,13),"M371":(5,),"M372":(2,)}.items():
            source=gm.make(mid)[1].ev
            for eid in ids:
                pages,raw=[events[f"#{eid}#"]["page"] for events in (live[mid]["event"],source)]
                self.assertEqual(len(pages),len(raw))
                self.assertEqual([p["reqs"] for p in pages],[p["reqs"] for p in raw])
                for p,q in zip(pages,raw):
                    for c,d in zip(p["cmdblock"],q["cmdblock"]):
                        if c["cmd"]=="cmd_if":
                            self.assertEqual(c["reqs"],d["reqs"])
                            if eid in (10,11):self.assertEqual(c["reqs"],p["reqs"])
                if eid==2:
                    def other(p):
                        return p[0]["cmdblock"][0]["cmdblocks"][1][0]["reqs"]
                    self.assertEqual(other(pages),other(raw))
                elif eid==11:
                    self.assertEqual(pages[2],raw[2])
                    self.assertEqual(source["#11#"]["spawndist"],5)
        events=live["M369"]["event"]
        self.assertEqual(events["#11#"]["spawndist"],5)
        self.assertEqual(events["#143#"]["reqs0"],events["#6#"]["page"][1]["reqs"])
        self.assertEqual(events["#143#"]["reqs0"],[gm.flag("G926")])


if __name__=="__main__":
    if sys.argv[1:2] not in (["--verify"],["--engine"]):
        unittest.main()
    failed=[]
    for case in sys.argv[3:]:
        tag=f"winter_{sys.argv[2]}_{case}"
        if sys.argv[1]=="--engine":launch(tag,case)
        try:
            verify(tag,case)
        except AssertionError as fail:
            failed.append(AssertionError(tag,fail))
    if failed:raise ExceptionGroup("Winter route regressions",failed)
