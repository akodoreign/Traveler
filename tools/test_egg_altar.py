"""Egg Caves. Native --engine order: rescue, win, help_out, fall_help_out,
escape, lose, fall_lose, yosai, four, five, joined, rite, sumai. Both fights end in victory. "lose" tests the
lost persuasion branch with Ryozo among the opponents.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import egg_altar

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS = "G100,G101,G011,G012,G013,G014,G015,G021,G022,G024,G040,G041,G042,G043,G044,G1227=7,G293=7,G294=3"
INTRO = ["wait 1650", CHECK]
TALK = ["goto 58 28 8500", "talkto 58 30", "until G1840 28500", "wait 740", CHECK]
PASSAGE = ["goto 67 34 10900", "hold up 650", "until G1841 9500", "wait 3850", CHECK]
FIGHT = ["talkto 66 34", "until G1842 98500", "wait 1100", CHECK]
LEAVE = ["goto 58 23 9700", "goto 58 5 9500", "hold down 1080", "untilmap M132 9200", "wait 1330", CHECK]
BACK = ["goto 62 49 7400", "hold up 1050", "untilmap M133 9200", "wait 1450", CHECK]


def run(case, steps, x=58, z=18, start="M133", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="P123,P124", hour=13):
    import playbot
    name = "egg_" + case
    target = Path("tmp") / ("eggs_" + uuid.uuid4().hex + ".bin")
    args = ["eggtrace " + case, f"clock {hour}", *extra]
    if save:
        args.append("eggsave " + save + " " + target.as_posix())
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead="P100",
                              lv="32", choice=choice, extra=args, quiet=True, hidden=True, secs=205)
    log = (OUT/name/"log.txt").read_text(errors="replace")
    rows = [line.split() for line in re.findall(r"\[EGG\] (.*)", log)]
    print(case, *rows, *re.findall(r"\[BEAT\] (.*)", log), sep="\n")
    assert not late and "BOT finished" in log

    assert not any(s in log for s in ("NOT set", "NOT reached", "BOT threw ", "AN ERROR",
                                      "Exception in thread", "missing scene actor", "BOT STUCK"))
    if save:
        src = Path(playbot.TOOL)/target
        assert "[EGG-SAVE]" in log
        (OUT/name/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    verify(case, rows, log)
    return rows, log


def reload_game(seed, case, steps, save=None, mid="M133", choice="0,0"):

    import playbot
    payload = (OUT / ("egg_" + seed) / "state.bin").read_bytes()
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, [f"untilmap {mid} 28000", "wait 2670", CHECK, *steps],
                        17, 11, "M903", "G000", save=save, extra=["loadsave " + dest.stem[4:],"tank"], party="", choice=choice)
        assert "LOADSAVE done on "+mid in log
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()


def rescue():
    return run("rescue", [*INTRO, *TALK, *PASSAGE], flags=FLAGS+",G017,G018", choice="0,1",save="G1841")


def escape():
    return run("escape", [*INTRO, *TALK, *PASSAGE], choice="1,0,1", save="G1841")


def win():
    return reload_game("rescue","win",[*LEAVE,*BACK,"goto 58 23 9400","goto 66 32 12400", *FIGHT], "G1842")


def lose():
    return reload_game("escape","lose",[*LEAVE,*BACK,"goto 58 23 9400","goto 66 32 12400", *FIGHT,"until G1843 13500", "wait 1270", CHECK], "G1843")


def help_out():
    return reload_game("win","help_out", ["goto 58 28 10500","talkto 58 30","until G1843 7000",
                                            "wait 850",CHECK],"G1843")


def collapse(seed):
    return reload_game(seed,"fall_"+seed,["goto 58 26 10900","hold down 1320","untilmap M102 14800",
                                           "wait 7500",CHECK])


TEAMS={"yosai":"P123,P132","four":"P123,P124,P132","five":"P123,P124,P125,P132",
       "joined":"P123,P122,P132"}


def party_check(case):
    # Approach from the open tunnel so the whole formation has room to spawn.
    # Keep the normal talk range, as in the saved-game return above.
    approach = [f"shot egg_{case}_entry", "goto 58 23 9400", "goto 66 32 12400", f"shot egg_{case}_talk"]
    return run(case, [*INTRO, *approach, *FIGHT], start="M133", x=58, z=18,
               flags=FLAGS+",G045,G046,G047,G048,G608,G1840,G1841,G055=2,G1227=334",
               party=TEAMS[case],extra=["tank"])



def rite():
    run("rite", [*INTRO,*FIGHT,"until G1843 19000","wait 1260",CHECK], start="M133",x=66,z=32,
        flags=FLAGS+",G045,G047,G1840,G1841,G055=3,G1227=334",party="",extra=["tank","eggchoose"])


def sumai():
    """Run the current match and the solo combat fallback with Ryozo's ID reserved."""
    import playbot
    for mode in ("fallback", "win", "lose"):
        fallback = mode == "fallback"
        name = "egg_sumai" if fallback else "egg_sumai_" + mode
        steps = ["wait 1640", CHECK, "talkto 52 16"]
        if fallback:
            steps.append("untilmap M812 16800")
        else:
            steps.append("until G1231 105000")
        steps.extend(["untilmap M101 105000", "wait 2240", CHECK, "wait 640"])
        extra = ["tank", "eggfallback"] if fallback else ["mini " + mode]
        _, late = playbot._launch(name, "M101", 52, 19, steps, vars_="G010", lead="P100",
                                  party="P123", lv="24", choice="1", extra=extra,
                                  quiet=True, hidden=True, secs=165)
        log = (OUT / name / "log.txt").read_text(errors="replace")
        assert not late and "BOT finished" in log and "CHOICE 1: Sumai match" in log
        assert not any(k in log for k in ("NOT reached", "NOT set", "BOT STUCK", " threw ",
                                            "AN ERROR", "Exception in thread", "Seppun Ryozo")), mode
        teams = [row.split() for row in re.findall(r"\[TEAM\] (.*)", log)]
        assert len(teams) == 2 and all(row[0] == "M101" and row[4] == "-P100-P123" for row in teams)
        if fallback:
            assert "[EGG] field ring unavailable" in log
            assert "sumai party restored: 2" in log and "battle shot 1 M812: Ashigaru Archer" in log
        else:
            verdict = 1 if mode == "win" else 2
            assert f"mini-game field_sumai result {verdict}" in log and "BOT MAP M812" not in log
            assert teams[1][1:3] == (["1", "3"] if mode == "win" else teams[0][1:3])
        print(name, teams[1][1:3], teams[1][4], flush=True)


def verify(case, rows, log):
    teams = [ln.split() for ln in re.findall(r"\[TEAM\] (.*)",log)]
    assert teams and len(teams)==len(rows)
    for t in teams:
        assert t[1:3] == ["7","3"]
        if case=="rite":
            assert t[4]=="-P100"
        elif case not in TEAMS:
            assert t[4]=="-P100-P123-P124"
    first,last=rows[0],rows[-1]
    if case in ("lose","rite"):
        assert "battle shot 1 M813: Nezumi Shaman, Nezumi Warrior, Seppun Ryozo" in log
        assert "Wrestler" not in log
    if case in ("win",*TEAMS):
        assert "battle shot 1 M813: Nezumi Shaman, Nezumi Warrior, Nezumi Warrior" in log
    if case in ("rescue","escape"):
        assert [row[2] for row in rows]==["7","333","334"]
        assert [row[4:6] for row in rows]==[["29.0","15.0"],["33.5","18.5"],["33.0","17.0"]]
        assert last[1]==("11110000011000" if case=="rescue" else "10100000011000")
        assert teams[-1][5]==("2" if case=="rescue" else "3")
        assert log.count("MSG Nezumi Shaman: Shiny-man")==1
    elif case in ("win","lose"):
        assert [r[0] for r in rows[:3]]==["M133","M132","M133"]
        assert all(r[1:6]==first[1:6] for r in rows[1:3])
        assert "MSG Nezumi Shaman: Shiny-man" not in log
        assert "battle shot 1 M813" in log
        if case=="win":
            assert last[1:3]==["11110000011100","335"]
            assert "stat Squeak" in log
        else:
            assert last[1:3]==["10100100011110","336"]
            assert "MSG ???:" in log and "[BEAT] crawl" in log
    elif case=="rite":
        assert "[EGG-RITE] E122 starts wounded" in log
        assert "src=Seppun Ryozo skill=Egg Rite" in log
        assert last[1:3]==["10100100011110","336"]
    elif case=="help_out":
        assert last[1:3]==["11110000011110","336"]
    elif case.startswith("fall_"):
        assert first[1][12]=="1" and last[0]=="M102" and last[1][4]=="1"
        assert last[1][3:6]==("011" if case=="fall_lose" else "110")
        assert "[BEAT] fall" in log
    elif case in TEAMS:
        assert first[-1]==last[-1]=="-P100-"+TEAMS[case].replace(",","-")
        assert "party full" not in log and "MSG Togashi Yosai" not in log
        assert "[SQUEAK] 1 %d 0 0" % int(case=="joined") in log.split("[EGG]")[-1]
        if case in ("four","five"):
            assert "[BEAT] scatter" in log and "Squeak guards the rear" in log
        else:
            assert "stat Squeak" in log
        assert last[1:3]==["11110000011100","335"]


def commands(row):
    if isinstance(row,dict):
        if "cmd" in row:
            yield row
        for part in row.values():
            yield from commands(part)
    if isinstance(row,list):
        for part in row:
            yield from commands(part)


class AltarTest(unittest.TestCase):
    def test_rebuild(self):
        import gen_maps
        height, events = gen_maps.make("M133")
        self.assertTrue((height.hgt[:23,56:61]==2).all())
        e=events.ev
        def speech(row):
            return sorted(json.dumps(c,sort_keys=True) for c in commands(row) if c["cmd"]=="cmd_showmsg")
        old=speech(e["#10#"])
        # The stock "wait at the inn" and its confirmation are obsolete
        # here. Neither can play when no traveller was dismissed.
        old=[c for c in old if "Togashi Yosai" not in c]
        egg_altar.altar(e)
        self.assertEqual(old,speech([e[f"#{n}#"] for n in (4,9,10,86)]))
        self.assertEqual(len(old),69)
        self.assertEqual(e["#10#"]["pos"][:3],[67,3,37])
        self.assertEqual(e["#9#"]["mdlid"],"EP120")
        self.assertEqual([c["gid"] for c in commands(e["#9#"]) if c["cmd"]=="cmd_battle1"],[10,11])
        self.assertEqual(sum(c.get("lvar")=="G055" and c["op"]=="+=" for c in commands(e["#4#"])),3)
        self.assertEqual(sum(c["cmd"]=="cmd_choices" for c in commands(e["#4#"])),6)

    def test_ryozo_and_wrestler(self):
        data=PROJECT/"data"
        enemies=json.loads((data/"enemy.json").read_bytes())
        gvars=json.loads((data/"gvar.json").read_bytes())
        groups={g["gid"]:[e["id"] for e in g["enemies"]]
                for g in json.loads((data/"map.json").read_bytes())["M001"]["encount"]}
        self.assertEqual(groups[900],["E121"])
        self.assertEqual(groups[6],["E120"])
        self.assertEqual(groups[11],["E106","E102","E122"])
        self.assertEqual(groups[10],["E106","E102","E102"])
        for id_,name,portrait,flag in (("E121","Wrestler","EP742","G2251"),
                                        ("E122","Seppun Ryozo","EP748","G2282")):
            foe=enemies[id_]
            self.assertEqual((foe["name"],foe["mdlid"],foe["rt_species"]),(name,portrait,flag))
            self.assertIn(name,gvars[flag]["name"])
        r=enemies["E122"]
        self.assertEqual([(c["skillid"],c["rate"]) for c in r["ai"][0]["cmds"]],[(None,40),("S131",60)])
        for key in ("exp","money","jxp"):
            self.assertEqual(r[key],enemies["E121"][key])
        self.assertFalse(any(r[f"item{n}"]["itemid"] for n in range(4)))


    def test_install(self):
        m=json.loads((PROJECT/"data/map.json").read_bytes())["M133"]
        snapshot=deepcopy(m)
        egg_altar.altar(m["event"])
        self.assertEqual(m,snapshot)
        self.assertEqual(tuple(json.loads((ROOT/"tools/_objectives.json").read_bytes())[331:336]),
                         egg_altar.OBJECTIVES)
        for n in ("#9#","#10#","#86#"):
            e=m["event"][n]
            for p in e["page"]:
                if p["cmdblock"]:
                    self.assertIn(egg_altar.OPEN,p["reqs"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["--engine"]:
        case=sys.argv[2]
        if case in TEAMS:
            party_check(case)
        elif case.startswith("fall_"):
            collapse(case[5:])
        else:
            globals()[case]()
    else:
        unittest.main()
