"""Run --engine stall, dine, report in order for the two reloads."""
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import drop_soup as soup

ROOT=Path(__file__).resolve().parents[1]
PROJECT=ROOT/"_tools/rpgcobo-tool/project"
CHECK="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))
FLAGS="G010,G011,G012,G100,G101,G1227=3"
DINE=["goto 109 30 7000","talkto 109 32","until G1822 29000","wait 1050",CHECK]
ASK=["goto 113 31 7000","goto 113 32 5500","talkto 113 34","until G013 17600","wait 1160",CHECK]
OUT=["goto 105 31 6700","goto 101 31 6100","goto 101 34 6600","untilmap M123 13000","wait 1700",CHECK]
BACK=["goto 19 10 5400","goto 19 8 5800","untilmap M103 13500","wait 2110",CHECK]


def run(case,steps,choices="0,0,0",flags=FLAGS,x=109,z=30,start="M103",extra=None,party="",save=None):
    import playbot
    name="soup_"+case
    out=ROOT/"_art/preview/bot"/name
    path=Path("tmp")/("soup_"+uuid.uuid4().hex+".bin")
    args=["clock 14","souptrace "+case]+(extra or [])
    if save:
        args+=["soupstate "+save+" "+path.as_posix()]
    _,late=playbot._launch(name,start,x,z,steps+["wait 620"],choice=choices,vars_=flags,party=party,
                            lead="P100",lv="12",extra=args,quiet=True,hidden=True,secs=235)
    log=(out/"log.txt").read_text(errors="replace")
    rows=[s.split() for s in re.findall(r"\[SOUP\] (.*)",log)]
    print(case,*rows,sep="\n")
    if save:
        src=Path(playbot.TOOL)/path
        assert "[SOUP-SAVE]" in log
        (out/"state.bin").write_bytes(src.read_bytes())
        src.unlink()
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread","NOT set","NOT reached"," threw ","STUCK","AN ERROR"))
    return log,rows


def reload_game(seed,case,mid,steps,choices="0,0,0",save=None):
    import playbot
    payload=(ROOT/"_art/preview/bot"/("soup_"+seed)/"state.bin").read_bytes()
    assert len(payload)>1024
    saves=Path(playbot.TOOL)/"savedata"
    saves.mkdir(exist_ok=True)
    slot=next(n for n in range(90,97) if not (saves/f"save{n:03d}.bin").exists())
    dest=saves/f"save{slot:03d}.bin"
    with dest.open("xb") as out:
        out.write(payload)
    try:
        log,rows=run(case,["untilmap "+mid+" 28000","wait 2660",CHECK]+steps,
                     choices,"G000",17,11,"M903",extra=[f"loadsave {slot}"],save=save)
        assert "LOADSAVE done on "+mid in log
        return log,rows
    finally:
        if dest.exists() and dest.read_bytes()==payload:
            dest.unlink()



BEFORE=["100000","315","0","M103","54.5","16.0"]
AFTER=["110000","316","0","M103","56.5","17.0"]


def check_meal(log):
    scenes={p[0]:list(map(float,p[1:])) for p in
            (s.split() for s in re.findall(r"\[DINNER\] (.*)",log))}
    sit,drink,laugh,pay,left=(scenes[k] for k in ("sit","drink","laugh","pay","left"))
    assert all(max(v[:2])<2.60 for v in (sit,drink,laugh,pay))
    assert drink[2]>sit[2]+.25 and abs(laugh[2]-sit[2])<.01
    assert max(abs(drink[i]-drink[2]) for i in (3,4))<.1
    assert abs(drink[5]-drink[6])<.08
    assert sit[8]==drink[8]==laugh[8]==0 and pay[8]==left[8]==1
    assert left[0]>sit[0]+.2 and left[10]<sit[10]-1.8
    assert "missing scene actor" not in log


def check_report(row):
    # A held confirm may initiate the ordinary rumour after the exchange.
    assert row[1:4] in (["111000","4","0"],["111100","4","1"])
    assert row[4]=="M104"


def whole():
    log,rows=run("whole",["wait 1650",CHECK,"shot soup_whole_start",*DINE,
                        "shot soup_whole_after",*ASK,"shot soup_whole_kiyo"])
    assert [r[1:] for r in rows[:2]]==[BEFORE,AFTER]
    check_report(rows[2])
    check_meal(log)


def stall():
    log,rows=run("stall",["wait 1890",CHECK,"shot soup_stall_wait",*OUT,*BACK],
        save="G1821")
    assert rows==[[m,*BEFORE] for m in ("M103","M123","M103")]


def dine():
    log,rows=reload_game("stall","dine","M103",[*DINE,"shot soup_dine_after",*OUT,*BACK],save="G1822")
    assert rows==[["M103",*BEFORE]]+[[m,*AFTER] for m in ("M103","M123","M103")]
    check_meal(log)


def report():
    log,rows=reload_game("dine","report","M103",[*ASK,"shot soup_report_done"])
    assert rows[0][1:]==AFTER and "[DINNER]" not in log
    assert "[CUSTOMER] 10 side_taneo 52.40 14.35" in log
    check_report(rows[1])


def legacy():
    t=["goto 107 31 5100","talkto 107 33","wait 1320",CHECK]
    k=["goto 113 31 6300","goto 113 32 4300","talkto 113 34","wait 1910",CHECK]
    log,rows=run("legacy",["wait 1750",CHECK,*t,*t,*k,*k,"shot soup_legacy_home"],
                 flags=FLAGS+",G013,G019=1,G1227=4")
    assert [r[1:4] for r in rows]==[["001000","4","1"]]+[["001010","4","2"]]*2+[["001110","2","3"]]*2
    assert "[DINNER]" not in log


def pearl():
    k=["goto 113 31 6450","goto 113 32 4600","talkto 113 34"]
    log,rows=run("pearl",["wait 1660",CHECK,*k,"until G065 22000","wait 1770",CHECK,*k,"wait 1640",CHECK],
                 flags=FLAGS+",G013,G054,G1227=4",extra=["pearl"])
    items=re.findall(r"\[HAIRPIN\] (\d+) (\d+)",log)
    assert [r[1] for r in rows]==["001000","001001","001001"]
    assert items==[("1","0"),("0","1"),("0","1")] and log.count("Got Drop Soup.")==1
    stages=[row.split() for row in re.findall(r"\[RETURN\] (.*)",log)]
    assert [s[:2] for s in stages]==[["place","1"],["take","1"],["serve","0"],["home","0"]]
    assert stages[0][2:8]==["57.690","2.925","17.560","57.740","2.899","17.740"]
    assert float(stages[1][2])<57.69 and float(stages[1][3])>2.925
    assert all(float(s[6])>3.1 and float(s[7])<17.5 for s in stages[2:])
    assert log.count("[CUSTOMER] 4 side_kiyo 56.50 17.00 2.77 stand_f")==3


class DropSoupTests(unittest.TestCase):
    def test_drink_once(self):
        from pack_voices import key
        page = json.loads((PROJECT / "data/map.json").read_bytes())["M103"]["event"]["#23#"]["page"][1]
        lines = page["cmdblock"]
        drink = soup.beat("drink", 3870)
        self.assertEqual(lines.count(drink[0]), 1)
        start = lines.index(drink[0])
        self.assertEqual(lines[start-1:start+2], [soup.wait(1180), *drink])
        cue = lines[start+2]
        self.assertEqual((cue["name"], cue["text"]), ("", "He drinks. He starts to laugh, a big helpless laugh."))
        self.assertEqual(lines[start+3:start+5], soup.beat("laugh", 650))
        folder = PROJECT / "resource/voice_en"
        lookup = json.loads((folder / "index.json").read_bytes())["lines"]
        sound = (folder / "voice64.pak").read_bytes()
        self.assertEqual(lookup[key("", cue["text"])], [64, 0, len(sound)])
        self.assertEqual(hashlib.sha256(sound).hexdigest(),
                         "e1e447259cca479a248002bf5abd9bd0a5b0265aa3bbf7884bbf96999916b4df")

    def test_rebuild(self):
        import gen_maps
        events=gen_maps.make("M103")[1].ev
        maps={"M103":{"event":events}}
        gvars={}
        src=events["#23#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
        if src[-1]["cmd"]=="cmd_showmsg":
            src.append(soup.obj(4))
        kiyo,taneo=(deepcopy(events[k]["page"]) for k in ("#4#","#10#"))
        soup.apply(maps,gvars)
        once=deepcopy((maps,gvars))
        soup.apply(maps,gvars)
        self.assertEqual((maps,gvars),once)
        rebuilt=deepcopy(events["#4#"]["page"][:-2])
        moves=rebuilt[1]["cmdblock"]
        self.assertEqual([c for c in moves if c["cmd"]=="cmd_script"],
                         [soup.code(f'::Rokugan.pearlBeat("{key}");')
                          for key in ("approach","place","take","serve","home","end")])
        rebuilt[1]["cmdblock"]=[c for c in moves if c["cmd"] not in ("cmd_script","cmd_wait")]
        self.assertEqual(kiyo,rebuilt)
        self.assertEqual(taneo,events["#10#"]["page"][:-1])
        pages=events["#23#"]["page"]+[events["#4#"]["page"][-1]]
        staged=[c for pg in pages for c in pg["cmdblock"]]
        messages=lambda cs:[c for c in cs if c["cmd"]=="cmd_showmsg"]
        self.assertEqual(messages(src),messages(staged))
        self.assertEqual([5,2,2],[pg["trigger"] for pg in pages])
        self.assertEqual(staged.count(soup.setv("G013")),1)
        self.assertIn(soup.setv("G013"),pages[2]["cmdblock"])
        self.assertEqual([315,316,4],[c["rvar"] for c in staged if c.get("lvar")=="G1227"])
        self.assertEqual(staged[-1]["reqs"],[soup.flag("G019",3,">=")])
        self.assertEqual(staged[-1]["cmdblocks"][0],[soup.obj(2)])
        self.assertFalse(any(c.get("lvar")=="G019" for c in staged))

    def test_installed(self):
        data=PROJECT/"data"
        maps=json.loads((data/"map.json").read_bytes())
        gvars=json.loads((data/"gvar.json").read_bytes())
        events=maps["M103"]["event"]
        before=deepcopy(events)
        self.assertTrue(set(soup.FLAGS)<=set(gvars))
        soup.apply(maps,gvars)
        self.assertEqual(before,events)
        self.assertEqual([109,4,32,2],events["#23#"]["pos"])
        self.assertEqual([113,4,34,2],events["#4#"]["pos"])
        self.assertEqual([107,4,33,2],events["#10#"]["pos"])
        objectives=json.loads((ROOT/"tools/_objectives.json").read_bytes())
        self.assertEqual(tuple(objectives[314:316]),soup.OBJECTIVES)

    def test_pearl_asset(self):
        import kiyo_pearl
        for name, data in kiyo_pearl.build().items():
            self.assertEqual((PROJECT/"resource/native_environment"/name).read_bytes(),data)

    def test_seated_pose(self):
        from motfile import load
        from drop_soup_motion import local_matrix
        import numpy as np
        base=PROJECT/"resource/native_environment"
        idle=load(base/"taneo_chair.mot")["parts"]
        seated=load(base/"taneo_soup.mot")["parts"]
        self.assertEqual(len(idle),len(seated))
        for old,new in zip(idle,seated):
            for k in ("id","name","parent"):
                self.assertEqual(old[k],new[k])
            np.testing.assert_allclose(old["bind"],new["bind"])
            self.assertEqual(len(new["keys"]),186)
            if new["name"].startswith(("thigh","shin","foot","skirt")):
                for frame in (0,24,57,122,166,184):
                    self.assertEqual(old["keys"][0],new["keys"][frame])
        for frame,x,y in ((24,22.1,47.3),(57,10.2,70.9)):
            world={}
            for part in seated:
                a=local_matrix(part["keys"][frame]) @ world.get(part["parent"],np.eye(4))
                world[part["id"]]=a
                if part["name"] in ("handN","handF"):
                    np.testing.assert_allclose(a[3,:2],(x,y),atol=.5)


if __name__=="__main__":
    if len(sys.argv)==3 and sys.argv[1]=="--engine":
        globals()[sys.argv[2]]()
    else:
        unittest.main()
