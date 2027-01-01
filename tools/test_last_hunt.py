"""Run unittest or --engine win, retreat, load, defeat, embers, voice in separate invocations."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import last_hunt as hunt

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS = "G286,G255,G270,G054,G233,G234,G235,G236,G292,G1244=8,G1227=215"
INVESTIGATED = ",G1617,G1985,G1986,G1987"
GATE = ["goto 39 41 12500", "talkto 39 44", "untilmap M498 17000", "wait 1300", CHECK]
APPROACH = ["goto 44 19 12000", "goto 53 19 8500", "wait 800", CHECK]
RETREAT = ["goto 29 19 14000", "talkto 25 19", "untilmap M101 13000", "wait 1300", CHECK]


def commands(obj):
    if isinstance(obj, list):
        for child in obj:
            yield from commands(child)
    elif isinstance(obj, dict):
        if "cmd" in obj:
            yield obj
        for child in obj.values():
            yield from commands(child)


class LastHunt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        cls.maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.road=cls.maps["M101"]["event"]
        cls.nest=cls.maps["M498"]["event"]
        cls.raw=gen_maps.make("M101")[1].ev

    def test_rebuild_and_migration(self):
        import gen_maps
        for fresh in (False,True):
            maps=deepcopy({m:self.maps[m] for m in ("M101","M170","M498")})
            if fresh:
                maps["M101"]["event"]=deepcopy(self.raw)
            flags={}
            hunt.apply(maps,flags)
            snapshot=deepcopy(maps)
            hunt.apply(maps,flags)
            self.assertEqual(snapshot,maps)
            self.assertEqual(set(flags),set(hunt.FLAGS))
            self.assertTrue(all(v["defval"] is False for v in flags.values()))
            self.assertEqual(maps["M498"]["event"]["#10#"]["pos"],[56,3,20,3])
            self.assertEqual(maps["M101"]["event"]["#193#"]["pos"],[39,3,44,2])
            combined=dict(self.maps, **maps)
            gen_maps.migrate_journal_quest_acceptance(combined)
            self.assertEqual(snapshot["M101"]["event"]["#192#"],combined["M101"]["event"]["#192#"])
            if not fresh:
                self.assertEqual(maps["M101"],self.maps["M101"])
                self.assertEqual(maps["M498"],self.maps["M498"])
        line=json.dumps(gen_maps.quest_marker_records(self.maps)["M101"])
        data=(PROJECT/"plugin/rokugan/RokuganQuestData.sk").read_text(encoding="utf8")
        self.assertIn("M101 = "+line,data)

    def test_briefing_is_only_visible_with_the_team(self):
        from itertools import product
        from copy import deepcopy
        maps = {m: deepcopy(self.maps[m]) for m in ("M101", "M170", "M498")}
        maps["M101"]["event"] = deepcopy(self.raw)
        hunt.apply(maps, {})
        for source in (self.maps, maps):
            person, = [e for e in source["M101"]["event"].values() if e.get("mdlid") == "EP1170"]
            self.assertEqual(person["reqs0"], hunt.READY)
            for states in product((False, True), repeat=len(hunt.READY)):
                flags = {q["lvar"]: b for q, b in zip(hunt.READY, states)}
                ready = all(flags[q["lvar"]] == q["rvar"] for q in hunt.READY)
                for stage, expected in enumerate((3, 1, 2, 0)):
                    flags.update(G1985=stage >= 1, G1986=stage >= 2, G1987=stage >= 3)
                    # Native RPGEvent checks from the last page down.
                    active = [i for i, p in enumerate(person["page"])
                              if all(q["op"] == "==" and flags[q["lvar"]] == q["rvar"]
                                     for q in p["reqs"])]
                    self.assertEqual(active, [expected] if ready else [], (flags, source is self.maps))

    def test_preserves_every_spoken_line_and_mai(self):
        from collections import Counter
        def lines(obj):
            return Counter((c["name"],c["text"]) for c in commands(obj)
                           if c["cmd"]=="cmd_showmsg" and c["name"])
        original=next(e for e in self.raw.values() if e.get("mdlid")=="EP1170")
        events=[self.road[f"#{i}#"] for i in (19,191,192,193)]+[self.nest]
        self.assertEqual(lines(original),lines(events))
        self.assertIn(hunt.ADMISSION,[c.get("text") for c in commands(self.road["#191#"])])
        self.assertIn(("Yogo Mai",'"One thing unmade."'),lines(self.nest["#11#"]))
        self.assertIn(hunt.flag("G1986"),self.road["#192#"]["page"][0]["reqs"])
        self.assertIn(hunt.flag("G1987"),self.road["#193#"]["page"][0]["reqs"])
        self.assertIn(hunt.flag("G1213",False),self.road["#19#"]["reqs0"])

    def test_party_battle_retry_and_close(self):
        def members(event):
            return [(c["playerid"],c["slot"]) for c in commands(event) if c["cmd"]=="cmd_memberop"]
        gate=self.road["#193#"]
        self.assertEqual(members(gate),[("P124",-1),("P123",-1)])
        self.assertEqual(str(gate).count("::Rokugan.partyCount() < ::Rokugan.partyCap()"), 2)
        for n in (1,10,11):
            self.assertEqual(members(self.nest[f"#{n}#"]),[("P123",None),("P124",None)])
        cmds=list(commands(self.nest))
        self.assertEqual([(c["gid"],c["losefunc"]) for c in cmds if c["cmd"]=="cmd_battle1"],[(170,1)])
        for key in ("G1213","G1968","G1969"):
            self.assertEqual(cmds.count(hunt.setv(key)),1)
        fire=list(commands(self.nest["#11#"]))
        self.assertIn(hunt.flag("G1968"),self.nest["#11#"]["page"][0]["reqs"])
        self.assertLess(fire.index(hunt.setv("G1969")),fire.index(hunt.setv("G1213")))
        self.assertEqual([c["num"] for c in cmds if c.get("num") and "I130" in str(c)],[3])
        self.assertNotIn("G1227",str([self.nest,gate]))

    def test_terrain_and_objectives(self):
        terrain=PROJECT/"data/mapdata"
        self.assertEqual((terrain/"M498.bw").read_bytes(),(terrain/"M170.bw").read_bytes())
        env=PROJECT/"resource/native_environment"
        self.assertTrue((env/"rows/M498.json").is_file())
        from human_fit import read
        for suffix in (".mdl",".pm"):
            self.assertTrue(read("resource/native_environment/hunt_silk_fire"+suffix))
        obj=json.loads((ROOT/"tools/_objectives.json").read_bytes())
        self.assertEqual(tuple(obj[285:290]),hunt.OBJECTIVES)


def run(case, x, z, steps, choices, flags=FLAGS, extra=None, level="54", start="M101"):
    import playbot
    name = "hunt_" + case
    _, late = playbot._launch(name, start, x, z, steps + ["wait 700"], choice=choices, vars_=flags,
                             lead="P100", lv=level, extra=["clock 11"]+(extra or []),
                             hidden=True, quiet=True, secs=260)
    log = (ROOT/"_art/preview/bot"/name/"log.txt").read_text(errors="replace")
    rows = [s.split() for s in re.findall(r"\[HUNT\] (.*)", log)]
    print(case, *rows, sep="\n")
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread", "NOT set", "NOT reached", " threw ",
                                      "BOT STUCK", "missing scene actor"))
    assert all(r[3]=="215" for r in rows)
    return log, rows


def win():
    steps = ["wait 950", CHECK, "shot hunt_win_yard", "talkto 36 24", "until G1989 8500",
             "wait 2110", "shot hunt_win_goro", "until G1985 11000", "wait 800", CHECK,
             "goto 34 20 5000", "talkto 34 24", "until G1986 9500", "wait 800", CHECK,
             "goto 31 20 5000", "talkto 31 24", "wait 1500", CHECK,
             "goto 31 20 5000", "talkto 31 24", "until G1987 9500", "wait 920", CHECK,
             "goto 39 20 8000", *GATE, "shot hunt_win_entry", *APPROACH,
             "shot hunt_win_den", "talkto 56 20", "until G1968 130000", "untilmap M498 13000",
             "wait 1300", CHECK, "shot hunt_win_silk",
             "goto 55 20 6500", "talkto 58 20", "until G1969 10500", "wait 1050", "shot hunt_win_fire",
             "until G1213 12500", "untilmap M101 14000", "wait 1300", CHECK, "shot hunt_win_return"]
    log, rows = run("win",36,20,steps,"0,0,1,0,0,0,0,0",extra=["tank"],level="78")
    assert [r[1] for r in rows]==["00000000","10000000","11000000","11000000","11100001",
                                  "11110001","11110001","11111001","11101111"]
    assert [r[7] for r in rows[:-1]]==["18.0","17.0","15.5","15.5","19.5","28.0","28.0","29.0"]
    assert all(r[2]=="-P100-P124-P123" and r[9]=="2" for r in rows[5:8])
    assert log.count("One thing unmade.")==1 and "We'll wait. We've waited a year." in log
    assert all(step in log for step in hunt.OBJECTIVES)
    assert rows[-1][1]=="11101111" and int(rows[-1][5])==int(rows[0][5])+3
    assert "P124" not in rows[-1][2] and "P123" not in rows[-1][2]


def assert_retry(rows, maps):
    assert [r[0] for r in rows]==maps
    for r in rows:
        assert r[4:6]==["8", "0"]
        if r[0]=="M498":
            assert r[1:3]==["11110001","-P100-P124-P123"]
            assert r[6:]==["M498", "28.0", "10.0", "2"]
        else:
            assert r[1:3]==["11100001","-P100"]
            assert r[6:]==["M101", "19.5", "22.0", "0"]


def retreat():
    import playbot
    path=Path("tmp")/("nest_"+uuid.uuid4().hex+".bin")
    steps=["wait 1100", CHECK, *GATE, *APPROACH, *RETREAT, *GATE, *RETREAT]
    log, rows=run("retreat",39,40,steps,"0,0,0,0",FLAGS+INVESTIGATED,["huntstate "+path.as_posix()])
    assert "[NEST] saved hunt" in log
    src=Path(playbot.TOOL)/path
    (ROOT/"_art/preview/bot/hunt_retreat/state.bin").write_bytes(src.read_bytes())
    src.unlink()
    assert_retry(rows, ["M101","M498","M498","M101","M498","M101"])


def defeat():
    steps=["wait 1100", CHECK, *GATE, *APPROACH, "talkto 56 20", "untilmap M101 130000",
           "wait 1300", CHECK, *GATE, *RETREAT]
    log, rows=run("defeat",39,40,steps,"0,0,0,0",FLAGS+INVESTIGATED,["huntweak"],level="1")
    assert "Retreat is a tactic." in log
    assert_retry(rows, ["M101","M498","M498","M101","M498","M101"])


def embers():
    # Victory and burning the silk are separate checkpoints. Exercise leaving
    # the cleared room without lighting the fire, then coming back for it.
    steps = ["wait 1100", CHECK, *GATE, *APPROACH,
             "goto 55 20 6500", "talkto 58 20", "wait 1300", CHECK,
             *RETREAT, *GATE, *APPROACH,
             "goto 55 20 6500", "talkto 58 20", "until G1969 10500",
             "until G1213 12500", "untilmap M101 14000", "wait 1300", CHECK]
    log, rows = run("embers", 39, 40, steps, "0,1,0,0,0", FLAGS+INVESTIGATED+",G1968")
    assert [row[0] for row in rows] == ["M101","M498","M498","M498","M101","M498","M498","M101"]
    for row in rows[:-1]:
        assert row[1][4:7] == "100" and row[5] == "0", row
        if row[0] == "M498":
            assert row[2] == "-P100-P124-P123" and row[6:] == ["M498", "29.0", "10.0", "2"]
        else:
            assert row[2] == "-P100" and row[6:] == ["M101", "19.5", "22.0", "0"]
    assert rows[-1][1:6] == ["11101111", "-P100", "215", "8", "3"]
    assert log.count("One thing unmade.") == 1


def voice():
    """Play the nest conversation at normal speed, including the reply and the aftermath."""
    import playbot
    from pack_voices import key
    event = json.loads((PROJECT/"data/map.json").read_bytes())["M498"]["event"]["#10#"]
    warning, = [c for c in commands(event) if c.get("name") == "Hiruma Goro"]
    assert warning["emo"] == "worried"
    voice_id = key(warning["name"], warning["text"])
    steps = ["wait 3400", "talkto 39 44", "untilmap M498 55000", "wait 2000", CHECK,
             *APPROACH, "talkto 56 20", "wait 1100", "shot goro_voice_warning",
             "until G1968 160000", "untilmap M498 16000", "wait 1350", CHECK,
             "goto 55 20 9500", "talkto 58 20", "until G1969 23000", "wait 1350", "shot goro_voice_fire",
             "until G1213 68000", "untilmap M101 30000", "wait 1300", CHECK]
    _, late = playbot.launch("goro_voice", "M101", 39, 40, steps, choice="0,0,0,0",
                             vars_=FLAGS+INVESTIGATED, lead="P100", lv="78",
                             extra=["clock 11", "tank", "hear"], secs=360,
                             hidden=True, quiet=True, fast=False, laptop=True)
    log = (ROOT/"_art/preview/bot/goro_voice/log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("NOT reached", "NOT set", "Exception in thread", "BOT STUCK"))
    assert log.count("HEAR END " + voice_id + " ") == 1 and "HEAR CUT " + voice_id not in log
    assert log.index("HEAR END " + voice_id) < log.index("Somebody has. Kill it, Hiruma.")
    rows = [s.split() for s in re.findall(r"\[HUNT\] (.*)", log)]
    assert rows[-1][0:6] == ["M101", "11101111", "-P100", "215", "8", "3"]
    print("Goro's warning finished before Michio replied. Three pouches on return.")


def load():
    import playbot
    payload=(ROOT/"_art/preview/bot/hunt_retreat/state.bin").read_bytes()
    assert len(payload)>1024
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot=next(n for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
    dest=saves/f"save{slot:03d}.bin"
    with dest.open("xb") as out:
        out.write(payload)
    try:
        steps=["untilmap M498 27000", "wait 2400", CHECK, *APPROACH, *RETREAT, *GATE]
        log, rows=run("load",17,11,steps,"0,0","G000",[f"loadsave {slot}"],start="M903")
        assert "LOADSAVE done on M498" in log
        assert_retry(rows, ["M498","M498","M101","M498"])
    finally:
        if dest.exists() and dest.read_bytes()==payload:
            dest.unlink()


if __name__=="__main__":
    if "--engine" in sys.argv:
        {c.__name__: c for c in (win, retreat, load, defeat, embers, voice)}[sys.argv[-1]]()
    else:
        unittest.main()
