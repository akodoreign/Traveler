"""Walking the two halves of the estate, out to the shrine and back.

--engine all makes its own isolated saves. --verify all rechecks their logs.
intro warning note west east regarden reashes complete bare only folded
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import dream_estate as story
from test_camellia_dawn import commands

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def verify(case,rows,log):
    from torii_gift import OBJECTIVES
    team=re.findall(r"\[ESTATE-TEAM\] (.*)",log)
    journals=re.findall(r"\[ESTATE-JOURNAL\] (.*)",log)
    checks=re.findall(r"\[ESTATE-CHECK\] \*custom-(\d+)",log)
    choices=re.findall(r"\[RT\] CHOICE \d+: (.*)",log)
    frames={a[0]:a[1:] for a in map(str.split,re.findall(r"\[ESTATE-BEAT\] (.*)",log))}
    assert len(team)==len(rows)==len(journals) and len(set(team))==1,team
    ally=case in ("note","east","reashes")
    assert team[0].startswith("-P100-P104" if ally else "-P104"),team
    first={"west":"10","east":"01","regarden":"10","reashes":"01",
           "complete":"11","old_ash":"01","old_petal":"10"}.get(case,"00")
    final={"west":"10","east":"01","warning":"10","note":"01","only":"10",
           "folded":"01","bare":"00"}.get(case,"11")
    awake=case in ("complete","only","bare","folded")
    assert "".join(rows[0][2:4])==first and "".join(rows[-1][2:4])==final,rows
    assert rows[-1][0]==("M302" if awake else "M300" if case in ("west","east") else "M301"),rows
    assert ("LOADSAVE done on " in log)==(first!="00")
    assert log.count("The dream shudders. Haruki wakes.")==int(awake)
    assert ("Haruki sets the child's go stone" in log)==(case=="complete")
    assert "BOT battle" not in log and "skip menu_save" not in log
    assert log.count("MSG Isawa Haruki: Dreamwalker.")==int(case=="intro")
    assert log.count("The forest estate, twelve years ago.")==int(case=="intro")
    if case=="intro":
        assert story.LAMP in log
        for key in ("capture730","rift595","garden912","ash1090","bridge682","gate693"):
            assert frames[key][-2:]==(["1","1"] if key in ("capture730","rift595") else ["0","0"]),frames
    expect={"warning":["Not yet.","Show her the warning she wrote."],
            "note":["Not yet.","Show her the note."],
            "intro":["Show her the warning she wrote.","Show her the note."],
            "only":["Show her the warning she wrote."],"folded":["Show her the note."],
            "bare":["Stay in the dream."],"regarden":["Show her the note."],
            "reashes":["Show her the warning she wrote."]}.get(case,[])
    if case in ("west","east","complete","bare","old_ash","old_petal"):
        expect.append("Return to the shrine. Keep my keys.")
        assert "80" in checks
    if case in ("old_ash","old_petal"):
        expect.append("Show her the note." if case=="old_petal" else "Show her the warning she wrote.")
    if awake:
        assert "7" in checks
        expect.append("Kneel beside him. (The dream will end.)")
    assert choices==expect,(case,choices,expect)
    if case in ("old_ash","reashes","complete"): assert "Go away. I'm thinking." in log
    if case in ("old_petal","regarden","complete"): assert "I was afraid of her. I think I still am." in log
    if case=="bare":
        assert "Do you know who I am?" in log and "uninvited. Rude." in log
    if case in ("warning","note"): assert rows[2][1:4]==["0","0","0"]
    if first[1]!=final[1]:
        assert "5" in checks and log.count("Haruki holds out the folded note.")==1
        assert frames["dark_note1180"][2:5]==["0","1","0"]
        assert frames["dark_read1240"][2:5]==["1","0","0"]
    if first[0]!=final[0]:
        assert "3" in checks and log.count("You wrote this. A warning.")==1
        assert frames["read1240"][2:5]==frames["warning1170"][2:5]==["0","0","1"]
    assert all(f[1]==("0" if ally else "1") for k,f in frames.items() if "read" in k)
    assert log.count("MSG : (A dream key.)")==final.count("1")-first.count("1")
    prev=rows[0]
    for i,row in enumerate(rows):
        mid,keys,light,dark,woke,seen,note,scroll,shown,stone,i167,i169,hire,days,obj,to,x,z,px,pz,time,flower,ash,child=row
        assert [hire,days]==["7","2"] and row[6:14]==prev[6:14],row
        assert int(keys)==int(light)+int(dark)+int(woke)
        assert all(int(row[j])>=int(prev[j]) for j in range(1,6)),row
        if prev[0]!=mid:
            assert row[2:4]==prev[2:4],row
            if mid=="M301": assert [px,pz]==["22.00","9.50"] and prev[0]=="M300"
            if mid=="M300": assert [px,pz]==["6.00","6.50"] and prev[0]=="M301"
        if mid=="M301":
            assert [seen,woke,flower,ash,child]==["1","0","18.00","10.50","1"],row
        if mid=="M302":
            assert [woke,px,pz]==["1","14.00","11.00"]
        if mid=="M300" and case=="intro": assert obj=="85"
        else:
            assert obj==("398" if mid=="M302" else "400")
            assert journals[i]==OBJECTIVES[int(obj)-398]
        if not ally:
            assert to==mid and (float(x),float(z))=={"M300":(7.5,7.),"M301":(28.,8.5),"M302":(28.,12.5)}[mid]
        if not case.startswith("old_"):
            assert note==i167 and i169==str(int(scroll=="1" or shown=="1"))
        prev=row


def read_result(case):
    log=(OUT/("estate_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[ESTATE\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE="G630,G651,G660,G662,G664,G671,G672,G673,G683,G689,G690,G691=0,G702,G1227=400,G293=7,G294=2"
def run(case, steps, x=44, z=19, start="M301", flags=BASE, save=None,
        extra=(), choice="0,1", party="P133,P131", hour=22.48, lead="P104", lv="43"):
    import playbot
    name = "estate_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("estate_" + uuid.uuid4().hex + ".bin")
    args = ["estatetrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"estatesave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=355)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[ESTATE-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def fixture(seed):
    return (OUT / ("estate_" + seed) / "state.bin").read_bytes()


def reload_game(seed, case, steps, save=None, mid="M301", choice="1", extras=()):

    import playbot
    payload = fixture(seed)
    assert len(payload) > 1024
    saves = Path(playbot.TOOL) / "savedata"
    saves.mkdir(exist_ok=True)
    dest = next(saves / f"save{n:03d}.bin" for n in range(90, 97) if not (saves / f"save{n:03d}.bin").exists())
    with dest.open("xb") as out:
        out.write(payload)
    try:
        rows, log = run(case, [f"untilmap {mid} 28000", "wait 5610", CHECK, *steps],
                        17, 11, "M903", "G000", save=save, extra=["loadsave " + dest.stem[4:],"tank",*extras], party="", choice=choice)
        assert "LOADSAVE done on " in log and rows[0][0]==mid,(case,mid)
        return rows, log
    finally:
        if dest.exists() and dest.read_bytes() == payload:
            dest.unlink()



HINTS=["item I167x1,I169x1"]
ALL=BASE+",G587,G629,G670,G679"
WAIT=["wait 1720",CHECK]

def talk(x,z,aim,key):
    return [f"goto {x} {z} 14700","face "+aim,"wait 440",CHECK,f"shot @name_{key}","hold z 118"]

PETAL=talk(39,19,"36 19","petal")
ASH=talk(71,21,"74 21","ash")
EAST=["goto 46 19 10200","goto 58 19 15300"]
WEST=["goto 60 19 10100","goto 46 19 14100"]
GATE=talk(44,20.5,"44 23.1","lantern")
SHRINE=[*GATE,"untilmap M300 29800",*WAIT,"shot @name_shrine"]
SLEEP=[*talk(15,12,"15 14","sleep"),"untilmap M301 33100",*WAIT,"shot @name_back"]
BRIDGE=[*talk(53.8,17.5,"56 17","child"),"untilmap M302 26700",*WAIT,"shot @name_cliff"]
DECLINE=["wait 2110","untilmap M301 21200","wait 1420",CHECK]

def key(flag):
    return ["until "+flag+" 24600","wait 1070","untilmap M301 25000","wait 1410",CHECK]

def engine(case):
    if case=="intro":
        return run(case,[*WAIT,"goto 15 12 8800","face 15 14","wait 415",CHECK,"hold z 118",
                      "untilmap M301 44800","wait 1330","untilmap M301 38600",*WAIT,
                      *PETAL,*key("G692"),*EAST,*ASH,*key("G693")],
                      12,13,"M300",ALL.replace(",G690","").replace(",G702","").replace("=400","=85"),
                      extra=HINTS,choice="0,0",save=case)
    if case=="bare":
        return run(case,[*WAIT,*PETAL,*DECLINE,*EAST,*ASH,*DECLINE,*WEST,
                      *GATE,*DECLINE,*SHRINE,*SLEEP,*BRIDGE],choice="1,0,0",party="")
    if case=="warning":
        return run(case,[*WAIT,*PETAL,*DECLINE,*PETAL,*key("G692")],
                   flags=BASE+",G629,G587",extra=HINTS,choice="1,0",save=case)
    if case=="note":
        return run(case,[*WAIT,*EAST,*ASH,*DECLINE,*ASH,*key("G693")],
                   flags=BASE+",G587,G670,G679",extra=HINTS,choice="1,0",save=case,
                   lead="P100",party="P104,P133")
    if case in ("west","east"):
        return reload_game("note" if case=="east" else "warning",case,
                          [*(WEST if case=="east" else []),*SHRINE],choice="0",save=case)
    if case in ("regarden","reashes"):
        if case=="regarden":
            path=[*PETAL,*DECLINE,*EAST,*ASH,*key("G693")]
        else:
            path=[*EAST,*ASH,*DECLINE,*WEST,*PETAL,*key("G692")]
        return reload_game("west" if case=="regarden" else "east",case,[*SLEEP,*path],
                           mid="M300",choice="0",save=case)
    if case=="complete":
        return reload_game("intro",case,[*ASH,*DECLINE,*WEST,*PETAL,*DECLINE,
                           *SHRINE,*SLEEP,*BRIDGE],choice="0,0")
    if case=="only":
        return run(case,[*WAIT,*PETAL,*key("G692"),*BRIDGE],
                   flags=BASE+",G670",extra=["item I169x1"],party="P131",choice="0,0")
    if case=="folded":
        return run(case,[*WAIT,*EAST,*ASH,*key("G693"),"goto 60 19 10100",*BRIDGE],
                   flags=BASE+",G587",extra=["item I167x1"],choice="0,0")
    raise KeyError(case)


class Estate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps={mid: row for mid,row in json.loads((PROJECT/"data/map.json").read_bytes()).items()
                  if mid in ("M300","M301","M302")}
        cls.e=cls.maps["M301"]["event"]

    def test_preserve(self):
        import stage_quests, gen_maps
        data=deepcopy(self.maps)
        story.apply(data)
        self.assertEqual(data,self.maps)
        fresh=gen_maps.make("M301")[1].ev
        stage_quests.retain_coast("M301",fresh,self.maps["M301"])
        for n in range(1,8):
            self.assertEqual(fresh[f"#{n}#"],self.e[f"#{n}#"])
        self.assertEqual(fresh["#80#"],self.e["#80#"])
        self.assertEqual(self.e["#79#"]["moveaction"],"rt_follow")
        self.assertRaises(ValueError,story.retain,"M301",fresh,self.maps["M301"])
        fresh=gen_maps.make("M301")[1].ev
        fresh["#80#"]=self.e["#7#"]
        self.assertRaises(ValueError,story.retain,"M301",fresh,self.maps["M301"])
        del fresh["#80#"]
        fresh["#4#"]["mdlid"]="EP002"
        self.assertRaises(ValueError,story.retain,"M301",fresh,self.maps["M301"])

    def test_window(self):
        site=self.e["#80#"]
        self.assertEqual(site["pos"],[44,4,23.1,2])
        self.assertEqual(site["reqs0"],story.BACK)
        p,=site["page"]
        self.assertEqual(p["reqs"],self.maps["M300"]["event"]["#5#"]["page"][2]["reqs"]+
                         [story.flag("G702")])
        self.assertEqual(p["trigger"],2)
        move,stay=p["cmdblock"][0]["cmdblocks"]
        self.assertEqual(stay,[])
        self.assertEqual(move,[story.go("M300",6.,6.5)])
        roads=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf8")
        self.assertIn('["M300", 22.0, 11.55,',roads)
        self.assertIn('["M301>M300"]',roads)
        self.assertIn('["M302", 28.0, 8.5,',roads)

    def test_hands(self):
        f=story.flag
        for n,obj,flags,done in ((3,"warning",["G629","G670"],"G692"),(5,"note",["G587"],"G693")):
            actor=self.e[f"#{n-1}#"]
            self.assertEqual(actor["mdlid"],"EP582")
            spot=self.e[f"#{n}#"]
            self.assertEqual(spot["pos"],[36,4,19,2] if n==3 else [74,4,21,2])
            pages=spot["page"]
            self.assertEqual(pages[-1]["reqs"],[f(done)])
            for pg in (pages[0],pages[-1]):
                self.assertFalse(any(c["cmd"] in ("cmd_choices","cmd_compute") for c in commands(pg)))
            self.assertEqual(len(pages),len(flags)+2)
            for key,pg in zip(flags,pages[1:-1]):
                self.assertEqual(pg["trigger"],2)
                self.assertEqual(pg["reqs"],[f(key),f(done,False)])
                opt,=[c for c in commands(pg) if c["cmd"]=="cmd_choices"]
                self.assertEqual(opt["text1"],"Not yet.")
                yes,no=opt["cmdblocks"]
                self.assertEqual(no,[])
                self.assertEqual([c["code"] for c in yes if c.get("code")],
                                 [f'::Rokugan.estateBeat("{s}");' for s in (obj,"read","keep")])
                self.assertFalse(any(c.get("itemid") for c in commands(pg)))
                self.assertEqual([(c["lvar"],c["op"],c["rvar"]) for c in commands(pg) if "lvar" in c],
                                 [(done,"=",True),("G691","+=",1)])
                self.assertEqual(yes[-3]["lvar"],done)
                self.assertEqual(yes[-2]["lvar"],"G691")

    def test_opening(self):
        from pack_voices import key
        first=self.e["#1#"]["page"][1]
        self.assertEqual(first["reqs"],[story.flag("G702",False),story.flag("G690")])
        self.assertEqual([c["code"] for c in commands(first) if c.get("code")],
                         [f'::Rokugan.estateBeat("{k}");' for k in
                          "play tug capture rift garden ash bridge gate".split()])
        self.assertEqual(sum(c.get("text")==story.LAMP for c in commands(first)),1)
        seen=[key(c["name"],c["text"]) for n in (1,3,5)
              for c in commands(self.e[f"#{n}#"]) if c.get("name")]
        self.assertEqual(seen,("838697483 1685567021 -1689161174 -2065104565 -71429701 -1725975835 "
              "-2065104565 -71429701 -1725975835 1715873349 862456598 862456598 -1779871016 "
              "2050171470 -1603062507").split())

if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(case)
    elif sys.argv[1:2]==["--verify"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(case)
    else: unittest.main()
