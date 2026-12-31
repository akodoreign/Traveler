"""Full reunion and old-save controls. No invincibility, battle substitution or stat edits.

python -B tools/test_eight_encounters.py --engine before 172/75/4 172/75/8 175/61/8
Use another label for a retake. All launches are serialized by engine_lock.
"""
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
    return dict(rounds=turns, outcome="defeat" if "DEFEATED" in txt else "victory",
                hp=current, initial=capacity, percent=round(100.*current/capacity,1),
                dead=sum(v[0]==0 for v in hp.values()), party=hp, levels=roster,
                dealt=dealt, taken=taken, healing=healing, adjustments=adjusted)


def run(label, case):
    assert re.fullmatch(r"[A-Za-z0-9_-]+",label)
    gid,level,count = map(int,case.split("/"))
    assert gid in (*range(154,174),175,176)
    args,flags = setup(level,count)
    if gid in (172,173,175):
        flags += ",G1207,G1801"
    if gid==175:
        flags += ",G1045,G1054,G1802"
    REPORT.mkdir(exist_ok=True)
    tag = label + "_" + case.replace("/","_")
    log=REPORT/(tag+".log")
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
    result=read(log,count)
    print(tag,result["outcome"],result["rounds"],result["percent"],result["dead"],flush=True)
    log.with_suffix(".json").write_text(json.dumps(dict(case=case,flags=flags,args=args,**result),indent=2))


class CompanionSlots(unittest.TestCase):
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
    if sys.argv[1:2]==["--engine"]:
        for item in sys.argv[3:]:
            run(sys.argv[2],item)
    else:
        unittest.main()
