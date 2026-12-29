"""Coast Road and Satomi. Each name is a separate --engine invocation.

Use test_egg_altar.py to prepare rescue, win, help_out and escape, lose.
With this script the two independent chains are
  dawn charm east arrive offer accept detour exit_again
  gone lost east_lost arrive_lost wait return escort
Detour reloads the same pre-gift save as accept, leaves town's tea house,
comes back and declines the blade. Wait declines the afternoon wait, then
return takes that wait on the next visit.
Also try already, old_lost, member, far, later, late and pack outside west after_lost.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import egg_return

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS = "G100,G101,G011,G012,G013,G014,G015,G021,G022,G024,G040,G041,G042,G043,G044,G293=7,G294=3"
FLAGS+=",G045,G047,G1840,G1841,G1842,G1843,G1227=336"
MOUTH=["until G1846 14000","wait 1290",CHECK]
SQUEAK=["talkto 94 23","until G051 19400","wait 1130",CHECK]
TEA=["until G1847 11700","wait 1070",CHECK]
ASK=["talkto 21 18","until G1848 11300","wait 1100",CHECK]
ANSWER=["talkto 21 18","until G053 12900","wait 1270",CHECK]

def run(case, steps, x=58, z=18, start="M133", flags=FLAGS, save=None,
        extra=(), choice="0,0", party="P123,P124", hour=13):
    import playbot
    name = "egg_" + case
    target = Path("tmp") / ("eggs_" + uuid.uuid4().hex + ".bin")
    args = ["eggtrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"eggsave {save} {target.as_posix()} {steps.count(CHECK)}")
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
    assert rows
    verify(case,rows,log)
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
        assert "LOADSAVE done on " in log and rows[0][0]==mid,(case,mid)
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()


EAST=["goto 186 22 42500","hold right 2050","untilmap M103 11200","wait 3190",CHECK]
TOWN=["goto 80 30 29900","goto 101 31 12500","goto 101 34 6600","untilmap M123 13200","wait 1240",CHECK]
EXIT_TEA=["goto 19 10 5400","goto 19 8 5800","untilmap M103 13500","wait 3580",CHECK]
SEE=["goto 102 31 5400","talkto 104 30","until G1850 8400","wait 1300",CHECK]
WEST=["goto 80 30 14500","goto 26 30 29000","goto 10 30 12000","until G053 10800","wait 960",CHECK]


def engine(case):
    if case=="escort":
        return reload_game("return",case,WEST,"G053","M103")
    if case=="later":
        return run(case,[CHECK,"goto 10 30 17000","until G053 10200","wait 890",CHECK], 30,30,"M103",
                   FLAGS+",G049,G050,G051,G1847,G1848,G1849,G1850,G1227=342",hour=5)
    if case=="detour":
        return reload_game("offer",case,[*EXIT_TEA,"goto 101 31 5800","goto 101 34 6200","untilmap M123 13800","wait 3150",CHECK,*ANSWER],"G053","M123",choice="1")
    if case=="exit_again":
        return reload_game("accept",case,[*EXIT_TEA,"goto 101 31 5800","goto 101 34 6200","untilmap M123 13800","wait 3150",CHECK],"G053","M123")
    if case in ("east","east_lost"):
        return reload_game("charm" if case=="east" else "lost",case,EAST,"G051","M102")
    if case in ("arrive","arrive_lost"):
        return reload_game("east" if case=="arrive" else "east_lost",case,[*TOWN,*TEA],"G1847","M103")
    if case=="outside":
        return reload_game("pack",case,[*EXIT_TEA,*SEE],"G1850","M123")
    if case=="west":
        return reload_game("outside",case,WEST,"G053","M103")
    if case=="wait":
        return reload_game("arrive_lost",case,[*ASK,"talkto 21 18","wait 1920",CHECK], "G1848","M123","1")
    if case=="return":
        return reload_game("wait",case,["talkto 21 18","until G1849 7600","wait 740",CHECK,*EXIT_TEA,*SEE],"G1850","M123")
    if case in ("after","after_lost"):
        return reload_game("accept" if case=="after" else "west",case,
                           EXIT_TEA if case=="after" else ["wait 2350","goto 26 30 10900","goto 45 30 12200",
                                                        "goto 62 30 10100",*TOWN,"wait 1280",CHECK],
                           mid="M123" if case=="after" else "M103")
    if case=="late":
        return run(case,[*TEA,"talkto 21 18","until G1849 10200","wait 1290",CHECK],
                   19,11,"M123",FLAGS+",G049,G050,G051,G1847,G1848,G1227=340",hour=23.5)
    if case=="old_lost":
        return run(case,["wait 2270",CHECK,"wait 1250",CHECK],19,11,"M123",
                   FLAGS+",G049,G050,G051,G053,G1227=10",hour=8)
    if case=="already":
        return run(case,[CHECK,*TEA,*ASK,*ANSWER],19,11,"M123",FLAGS+",G048,G049,G051,G1227=1",hour=8)
    if case=="member":
        return run(case,[CHECK,*MOUTH,*SQUEAK],96,25,"M102",FLAGS+",G048,G049",party="P123,P122",hour=4)
    if case=="far":
        return run(case,["wait 1870",CHECK,"goto 96 23 18200",*MOUTH],142,23,"M102",FLAGS+",G048,G049",hour=2)
    if case=="offer":
        return reload_game("arrive",case,[*ASK],"G1848","M123")
    if case in ("accept","refuse"):
        return reload_game("offer",case,ANSWER,"G053","M123","0" if case=="accept" else "1")
    if case in ("dawn","gone"):
        return reload_game("help_out" if case=="dawn" else "lose", case,
                          ["goto 58 26 11900","hold down 1320","untilmap M102 13500",*MOUTH], "G1846")
    if case in ("charm","lost"):
        return reload_game("dawn" if case=="charm" else "gone",case,SQUEAK,"G051","M102")
    if case=="home":
        return run(case, [CHECK,*TEA,*ASK,*ANSWER],19,11,"M123", FLAGS+",G048,G049,G051,G1846",hour=8)
    if case=="pack":
        return run(case,[CHECK,*TEA,*ASK,"talkto 21 18","until G1849 11600","wait 1780",CHECK],
                   19,11,"M123",FLAGS+",G050,G049,G051,G1846",hour=13,save="G1849")
    raise ValueError(case)


def verify(case, rows, log):
    first,last=rows[0],rows[-1]
    assert re.findall(r"\[HIRE\] ([0-9]+ [0-9]+)",log)==["7 3"]*len(rows)
    assert all(row[-2]==("-P100-P123-P122" if case=="member" else "-P100-P123-P124") for row in rows)
    complete=["10","M101","46.0","4.0"]
    goal=["1","M123","10.5","9.0"]
    if case in ("dawn","gone","far"):
        rescued=case!="gone"
        assert last[1]==("11000010000" if rescued else "01100010000")
        assert last[2:6]==["337","M102","47.0","11.5"]
        assert last[8]=="0" and last[-1]==("@-92-93-94-95-96" if rescued else "@-92-93-94-95")
        assert "[BEAT] huddle" in log
        if rescued:
            assert 6.<=float(last[7])<6.5 and last[6]==("1" if case=="dawn" else "0")
        else:
            assert last[6]==first[6] and abs(float(last[7])-float(first[7]))<.3
        if case=="far":
            assert first[3:6]==["M102","48.0","12.5"] and float(first[11])>68.
    elif case in ("charm","lost","member"):
        assert last[2:6]==goal and last[8:11]==["1","0","0"]
        assert log.count("Got Squeak's Charm.")==1
        assert last[-1]==("@" if case=="lost" else "@-97")
        assert "[BEAT] give" in log
        if case=="member": assert "-92" not in rows[-2][-1]
    elif case in ("east","east_lost"):
        assert [r[0] for r in rows]==["M102","M103"]
        assert first[1:6]==last[1:6] and last[2:6]==goal and last[8]=="1"
        assert last[-1]==("@-110" if case=="east" else "@")
    elif case in ("arrive","arrive_lost"):
        assert first[0]=="M103" and last[0]=="M123" and last[8]=="1"
        assert last[2:6]==["338","M123","10.5","9.0"]
        assert last[-1]==("@-2-81" if case=="arrive" else "@-2")
        assert log.count("You foolish, foolish boy.")==int(case=="arrive")
    elif case in ("wait","offer"):
        assert last[2:6]==["339" if case=="offer" else "340","M123","10.5","9.0"]
        assert last[1][7:]=="1100" and last[8:11]==["1","0","0"]
        assert abs(float(last[7])-float(first[7]))<.5 and last[6]==first[6]
    elif case in ("accept","refuse","detour","home","already"):
        take=case in ("accept","home","already")
        assert last[2:6]==complete and last[1][4:6]==("11" if take else "01")
        assert last[8]==first[8] and last[9:11]==(["1","0"] if take else ["0","1"])
        assert log.count("Got the Seppun Tanto.")==int(take)
        assert log.count("You foolish, foolish boy.")==int(case in ("home","already"))
        if case=="detour":
            assert rows[1][0]=="M103" and rows[1][-1]=="@-110"
            assert rows[2][1:6]==first[1:6]
    elif case in ("pack","late"):
        assert last[2:6]==["341","M103","52.0","15.0"]
        assert 18.<=float(last[7])<18.5 and last[6]==("1" if case=="late" else "0")
        assert last[-1]=="@" and last[9:11]==["0","0"]
    elif case in ("outside","return"):
        assert last[2:6]==["342","M103","5.0","15.0"]
        assert last[-1]=="@-111" and last[1][5]=="0" and last[8]==first[8]
        assert 18.<=float(last[7])<19. and first[6]==last[6]
    elif case in ("west","escort","later"):
        assert first[-1]=="@-111" and last[-1]=="@"
        assert last[2:6]==complete and last[1][4:6]=="01"
        assert last[8]==first[8] and last[9:11]==["0","0"]
        assert 18.<=float(last[7])<19. and first[6]==last[6]
        assert log.count("She leaves the coast that evening. No gift.")==1 and "[BEAT] west" in log
    elif case in ("after","exit_again","after_lost","old_lost"):
        assert last[1:6]==first[1:6] and first[2:6]==complete and last[8:11]==first[8:11]
        assert not any(t in log for t in ("You foolish, foolish boy.","Got the Seppun Tanto.","She leaves the coast"))
        if last[0]=="M103" or case in ("after_lost","old_lost"): assert last[-1]=="@"
    else:
        raise AssertionError(case)


class ReturnTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import gen_maps
        ids=("M102","M103","M123")
        cls.fresh={mid:{"event":gen_maps.make(mid)[1].ev} for mid in ids}
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        # The real builder numbers objectives between make() and the final pass.
        # Confine that pass's registry and script writes to a disposable project.
        with TemporaryDirectory() as d, patch.object(gen_maps,"HERE",d), patch.object(gen_maps,"PROJ",d):
            (Path(d)/"plugin/rokugan").mkdir(parents=True)
            (Path(d)/"_objectives.json").write_bytes((ROOT/"tools/_objectives.json").read_bytes())
            gen_maps.objective_pass(cls.fresh)
        maps=json.loads((PROJECT/"data/map.json").read_bytes())
        cls.shipped={mid:{"event":maps[mid]["event"]} for mid in ids}

    def test_rebuild_each_map(self):
        original=deepcopy(self.fresh)
        for mid,num in (("M102",91),("M103",110),("M123",81)):
            self.assertNotIn(f"#{num}#",original[mid]["event"])
        once=deepcopy(original)
        egg_return.apply(once,{})
        for mid in original:
            copy=deepcopy(once)
            copy[mid]=deepcopy(original[mid])
            egg_return.apply(copy,{})
            self.assertEqual(copy,once)
        installed=deepcopy(self.shipped)
        egg_return.apply(installed,json.loads((PROJECT/"data/gvar.json").read_bytes()))
        self.assertEqual(installed,self.shipped)
        self.assertEqual(json.loads((ROOT/"tools/_objectives.json").read_bytes())[336:342],list(egg_return.OBJECTIVES))

    def test_story_and_rewards(self):
        from test_egg_altar import commands
        m=deepcopy(self.fresh)
        def script():
            return [*commands(m["M102"]["event"]["#12#"]),*commands(m["M102"]["event"].get("#91#")),
                    *commands(m["M123"]["event"]["#3#"]),*commands(m["M123"]["event"]["#2#"]),
                    *commands(m["M103"]["event"].get("#112#"))]
        def stock(cmds):
            return sorted(json.dumps(c,sort_keys=True) for c in cmds if c["cmd"] in ("cmd_showmsg","cmd_itemop"))
        # The two mutually exclusive routes now finish on different maps.
        end=m["M123"]["event"]["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0][-2]
        self.assertEqual(end["text"],"Objective: back to the Wall.")
        pre=stock([*script(),end])
        old=deepcopy(m["M123"]["event"]["#2#"]["page"])
        egg_return.apply(m,{})
        self.assertEqual(pre,stock(script()))
        self.assertEqual(old,m["M123"]["event"]["#2#"]["page"][:3])
        for flag in ("G051","G052","G053","G060"):
            sets=[c for c in script() if c["cmd"]=="cmd_compute" and c["lvar"]==flag]
            self.assertEqual(len(sets),2 if flag=="G053" else 1)
            self.assertEqual(sets[0]["op"],"+=" if flag=="G060" else "=")
        for item in ("W107","A104"):
            self.assertEqual(sum(c["num"] for c in script() if c.get("itemid")==item),1)


if __name__=="__main__":
    if "--engine" in sys.argv:
        engine(sys.argv[-1])
    else:
        unittest.main()
