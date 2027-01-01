"""Full reunion and old-save controls. No invincibility, battle substitution or stat edits.

python -B tools/test_eight_encounters.py --engine watch 176/49/8 176/61/8 176/61/4 170/61/8
python -B tools/test_eight_encounters.py --inspect watch 176/49/8 176/61/8
python -B tools/test_eight_encounters.py --engine shrine 159/54/8 160/54/8
python -B tools/test_eight_encounters.py --engine glade 167/61/8 168/61/8 169/61/8
Use another label for a retake. All launches are serialized by engine_lock.
Create _art/preview/eight_encounters/LABEL.stop to finish after the current battle.
"""
from collections import Counter
from pathlib import Path
import json
import os
import re
import subprocess
import sys
import unittest

import encounter_context as ec
import engine_lock
import testbattle as tb

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "_tools/rpgcobo-tool"
REPORT = ROOT / "_art/preview/eight_encounters"


def setup(level, count, typical=False):
    assert count in (4,8)
    known = ec.ALL8[:count]
    gear = {(pid,slot):item for pid in known for slot,item in zip((0,3),ec.FKIT[pid])}
    if typical:
        gear = ec.typical_equip(known[0],known[1:],level,gear)
    party = ec.jobs_spec(ec.format_spec(known[0],known[1:],gear),level)
    return party, "G1162=1,G1363=1,G1160=" + ("0" if count==8 else "240")


def route(gid):
    """Set the branch conditions that still affect combat in a direct launch."""
    flags=[]
    if 154<=gid<=169:
        flags.extend(("G1800","G1801","G1172"))
    if 154<=gid<=163:
        # M445 starts the defence before X154 and closes it after X163.
        # Keep the optional three-clan Resolve benefit off in this baseline.
        flags.append("G1173")
    if gid==158:
        flags.append("G050")
    if gid in (159,160):
        flags.append("G1210")  # Jinnai and the abbot are inside the stockade.
    if gid in (160,162):
        flags.append("G1175")  # Kage holds one flank on both waves.
    if gid in (167,168,169):
        flags.extend(("G1190","G1191","G1195"))
        if gid>=168:
            flags.append("G1192")
        if gid==169:
            flags.extend(("G1193","G1196"))
    if gid==171:
        flags.extend(("G1618","G507"))
    if gid in (172,173,175):
        flags.extend(("G1207","G1801"))
    if gid==175:
        flags.extend(("G1045","G1054","G1802"))
    if gid==176:
        flags.extend(("G286","G1870","G1871","G1872"))
    return flags


def opening(txt):
    """The order preview is rolled before the jobs' first-action effects.

    EXEC records a queued attempt. A surprise round or Shosuro denial
    can still cancel it. Report actual hits against the party separately.
    """
    first=txt.split("[RT] order now:",2)[1]
    return dict(order=first.splitlines()[0].strip().rstrip(">").split(">"),
                surprise="[RT] surprise round (" in first,
                actions=re.findall(r"^EXEC SkillCommand src=(.+?) skill=",first,re.M))


def opening_pressure(txt, party):
    """Count positive damage packets, excluding misses, healing and later rounds."""
    first=txt.split("[RT] order now:",2)[1]
    losses=re.findall(r"^\[RT\] (.+?) loses its action \(([^)]+)\)",first,re.M)
    hits=Counter()
    for who, target, damage in re.findall(
            r"^\[RT\] dmg (.*?) -> (.*?) (\d+) \(HP \d+/\d+\)",first,re.M):
        if int(damage)>0 and who not in party and any(target.startswith(p+" ") for p in party):
            hits[who]+=1
    return dict(hits=dict(hits),cancellations=losses)


def read(log, count):
    txt = log.read_text(errors="replace")
    assert any(x in txt for x in tb.END_MARKS), log
    assert not re.search(r"EventRunner ERROR|Exception in thread|AN ERROR|BOT evalf .* threw",txt), log
    player = json.loads((TOOL/"project/data/player.json").read_bytes())
    stats = tb.party_hp(txt)
    expected = {player[k]["name"] for k in ec.ALL8[:count]}
    hp = {k:v for k,v in stats.items() if k in expected}
    assert set(hp)==expected, (expected, stats)
    turns = txt.count("[RT] order now")
    assert turns, log
    current,capacity = map(sum, zip(*hp.values()))
    dealt, taken, healing = 0, 0, 0
    for src,dst,value,miss,left,top in re.findall(
            r"\[RT\] dmg (.*?) -> (.*?) (-?\d+)( MISS)? \(HP (\d+)/(\d+)\)",txt):
        if miss:continue
        value=int(value)
        allied=any(dst.startswith(name+" ") for name in hp)
        if allied and value<0:
            healing+=min(-value,int(top)-int(left))
        elif allied:
            taken+=min(value,int(left))
        elif src in hp and value>0:
            dealt+=min(value,int(left))
    roster={name:int(lv) for name,lv in re.findall(r"\[RT\] stat (.+?) LV(\d+) HP",txt) if name in hp}
    adjusted=re.findall(r"\[RT\] reunion (.*)",txt)
    if count==4:assert not adjusted
    return dict(rounds=turns, opening=opening(txt), pressure=opening_pressure(txt,hp), outcome="defeat" if "DEFEATED" in txt else "victory",
                hp=current, initial=capacity, percent=round(100.*current/capacity,1),
                dead=sum(v[0]==0 for v in hp.values()), party=hp, levels=roster,
                dealt=dealt, taken=taken, healing=healing, adjustments=adjusted)


def inspect(log,gid,level,count):
    result=read(log,count)
    assert set(result["levels"].values())=={level},result["levels"]
    if 154<=gid<=163:
        if gid in (157,158) and count==8:
            leader="E570 HP9380" if gid==157 else "E571 HP21067"
            assert result["adjustments"]==[f"M898 X{gid} {leader} AGI320"],result["adjustments"]
        else:
            assert not result["adjustments"],"Only the fourth assault's leader can change."
    if gid in (172,173,175):
        expected={172:"M808 X172 E606 HP82000 AGI221",
                  173:"M809 X173 E607 HP235000 AGI275",
                  175:"M886 X175 E960 HP41000 AGI188"}
        assert result["adjustments"]==([expected[gid]] if count==8 else []),result["adjustments"]
    if gid==176:
        enemy=Counter(result["adjustments"])
        expected=Counter({"M814 X176 E588 HP8400 AGI275":1,"M814 X176 E589 HP10560 AGI141":2})
        assert enemy==(expected if count==8 else Counter()),enemy
    # The Scout job grants its perk from rank one, well before rank
    # ten adds it as a separate trait. Both openings are legitimate.
    if gid in (175,176) and result["opening"]["surprise"]:
        chance=20+3*ec.job_level(level)
        assert f"[RT] surprise round ({chance}%)" in log.read_text(errors="replace"),log
    if gid==170:
        assert not result["adjustments"],"The other Nest encounter must keep its normal stats."
    intro=result["opening"]
    foes=[x for x in intro["actions"] if x not in result["party"]]
    print(log.stem,result["outcome"],result["rounds"],result["percent"],result["dead"],
          "surprise" if intro["surprise"] else "regular","attempts",foes,result["pressure"],flush=True)
    return result


def run(label, case, review=False):
    assert re.fullmatch(r"[A-Za-z0-9_-]+",label)
    gid,level,count = map(int,case.split("/"))
    assert gid in (*range(154,174),175,176)
    args,flags = setup(level,count)
    flags=",".join([flags,*route(gid)])
    REPORT.mkdir(parents=True,exist_ok=True)
    tag = label + "_" + case.replace("/","_")
    log=REPORT/(tag+".log")
    if review:
        return inspect(log,gid,level,count)
    cmd=[str(TOOL/"rpgcobo.exe"),"-testplay","-battle","M001",str(gid),
         "-debuglv",str(level),"-rtauto","-rtfast","-rtvar",flags,"-rt",args]
    config=None
    if os.name=="nt":
        config=subprocess.STARTUPINFO()
        config.dwFlags|=subprocess.STARTF_USESHOWWINDOW
        config.wShowWindow=subprocess.SW_HIDE
    with log.open("x") as sink:
        proc = engine_lock.launch(cmd,cwd=TOOL,stdout=sink,stderr=subprocess.STDOUT,startupinfo=config)
    tb.wait_end(proc,log,600)
    result=inspect(log,gid,level,count)
    log.with_suffix(".json").write_text(json.dumps(dict(case=case,flags=flags,args=args,**result),indent=2))


class CompanionSlots(unittest.TestCase):
    def test_fourth_assault(self):
        maps=json.loads((TOOL/"project/data/map.json").read_bytes())
        waves=maps["M445"]["event"]["#17#"]["page"]
        def branch(i):
            return waves[i]["cmdblock"][1]["cmdblocks"][0]
        start,end=branch(1)[0],branch(7)[39]
        self.assertEqual([(op["lvar"],op["rvar"]) for op in (start,end)],
                         [("G1173",True),("G1173",False)])
        special,normal=branch(4)[3]["cmdblocks"]
        self.assertEqual((special[16]["gid"],normal[4]["gid"]),(158,157))
        for gid,lead in ((157,"E570"),(158,"E571")):
            fight=maps["M001"]["encount"][gid]
            self.assertEqual((fight["gid"],fight["mapid"]),(gid,"M898"))
            self.assertEqual([e["id"] for e in fight["enemies"]],[lead,"E569"])

    def test_reunion_boss_rooms(self):
        data=TOOL/"project/data"
        maps=json.loads((data/"map.json").read_bytes())
        enemies=json.loads((data/"enemy.json").read_bytes())
        # A legacy party still needs its original boss. Only the runtime
        # reunion check can raise these numbers after the roster is loaded.
        for gid,room,foe,hp,agi in ((172,"M808","E606",25766,221),
                                   (173,"M809","E607",150000,275),
                                   (175,"M886","E960",15000,131)):
            fight,=[f for f in maps["M001"]["encount"] if f["gid"]==gid]
            self.assertEqual(fight["mapid"],room)
            self.assertEqual([x["id"] for x in fight["enemies"]],[foe])
            self.assertEqual((enemies[foe]["MAXHP"],enemies[foe]["AGI"]),(hp,agi))
            self.assertTrue({"G1207","G1801"}<=set(route(gid)))

    def test_wave_flags(self):
        self.assertEqual({i for i in range(154,177) if "G1173" in route(i)},set(range(154,164)))
        self.assertEqual({i for i in range(154,177) if "G1195" in route(i)},{167,168,169})
        self.assertEqual({i for i in range(154,177) if "G1210" in route(i)},{159,160})
        self.assertEqual({i for i in range(154,177) if "G1175" in route(i)},{160,162})
        for gid in (167,168,169):
            self.assertNotIn(f"G{1192+gid-167}",route(gid))
        self.assertFalse(set(route(176)) & {"G1873","G1874"})

    def test_opening_pressure(self):
        log=("[RT] order now: Well Guardian>Haruki>\n"
             "EXEC SkillCommand src=Well Guardian skill=Strike attack\n"
             "[RT] Well Guardian loses its action (Shosuro denial)\n"
             "[RT] Well Guardian hit Haruki: HP 692/692\n"
             "[RT] dmg Oni -> Haruki Lash 0 MISS (HP 692/692)\n"
             "[RT] dmg Haruki -> Oni Jade Strike 200 (HP 780/780)\n"
             "[RT] dmg Oni -> Haruki The Stolen Name 97 (HP 692/692)\n"
             "[RT] order now: Haruki>Oni>\n"
             "[RT] dmg Oni -> Haruki Lash 85 (HP 595/692)\n")
        self.assertEqual(opening_pressure(log,["Haruki"]),dict(
            hits={"Oni":1},cancellations=[("Well Guardian","Shosuro denial")]))

    def test_first_action_and_ambush(self):
        text=("[RT] order now: Nest Onikage>Sayo>\n"
              "[RT] surprise round (50%)\n"
              "EXEC SkillCommand src=Sayo skill=Spear Throw attack\n"
              "[RT] order now: Nest Onikage>Sayo>\n"
              "EXEC SkillCommand src=Nest Onikage skill=Strike attack\n")
        self.assertEqual(opening(text),dict(order=["Nest Onikage","Sayo"],
                                            surprise=True,actions=["Sayo"]))
        self.assertEqual(ec.job_level(49),9)
        self.assertIn(["J110",1],ec.JOB["J010"]["rt_perks"])
        self.assertIn("P100+J010+9",setup(49,8)[0])
        self.assertNotIn("J110",setup(49,8)[0])
        self.assertNotIn("J126",setup(49,8)[0])
        for perk in ("J110","J126"):
            self.assertIn(perk,setup(61,8)[0])

    def test_ordinary(self):
        import balance_encounters as balance
        rows = [c for c in ec.plan(balance.PARTY) if c["map"] in ec.FINALE or c["kind"]=="postgame"]
        self.assertGreaterEqual(len(rows),126)
        for row in rows:
            with self.subTest(room=row["map"],group=row["gid"]):
                lead,party,gear = ec.parse_spec(ec.spec(row))
                self.assertEqual([lead]+party,ec.ALL8)
                self.assertIn("G1363=1",ec.rtvar(row).split(","))
                for pid in ec.ALL8:
                    self.assertEqual((gear[pid,0],gear[pid,3]),ec.FKIT[pid])

    def test_embarked(self):
        for count in (4,8):
            for level in (51,56,61,75,98):
                spec,flags=setup(level,count)
                lead,party,equip=ec.parse_spec(spec)
                self.assertEqual([lead]+party,ec.ALL8[:count])
                self.assertEqual(len(equip),2*count)
                self.assertTrue(flags.endswith("G1160=0" if count==8 else "G1160=240"))


if __name__=="__main__":
    if sys.argv[1:2] in (["--engine"],["--inspect"]):
        for item in sys.argv[3:]:
            if sys.argv[1]=="--engine" and (REPORT/(sys.argv[2]+".stop")).exists():
                print("Stopped before",item,flush=True)
                break
            run(sys.argv[2],item,sys.argv[1]=="--inspect")
    else:
        unittest.main()
