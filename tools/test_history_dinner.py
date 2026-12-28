"""Kafu and Nishi in the Hall of Honors. --engine all in order.

invite speech choice west cousin uncle joruri leave resume old legacy
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import sys
import unittest
import uuid

import history_dinner as story

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT/"_tools/rpgcobo-tool/project"
OUT = ROOT/"_art/preview/bot"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
CASES = __doc__.strip().splitlines()[-1].split()


def read_result(case):
    log=(OUT/("histories_"+case)/"log.txt").read_text(errors="replace")
    rows=[line.split() for line in re.findall(r"\[DINNER\] (.*)",log)]
    assert "BOT finished" in log and rows and not re.search(r"BOT evalf [^\n]+ threw ",log),case
    assert not any(s in log for s in ("NOT set","NOT reached","BOT threw ","AN ERROR",
                   "Exception in thread","missing scene actor","BOT STUCK","runtime error")),case
    verify(case,rows,log)
    print(case,"PASS",*rows[-1])
    return rows,log


BASE="G489,G490,G491,G493,G060=3,G1227=51"
def run(case, steps, x=52, z=31, start="M511", flags=BASE, save=None,
        extra=(), choice="0,1", party="", hour=15, lead="P103", lv="30"):
    import playbot
    name = "histories_" + case
    steps = [s.replace("@name",name) for s in steps]
    target = Path("tmp") / ("histories_" + uuid.uuid4().hex + ".bin")
    args = ["historytrace " + case, f"clock {hour}", *extra]
    if save:
        args.append(f"historysave {save} {target.as_posix()} {steps.count(CHECK)}")
    _, late = playbot._launch(name, start, x, z, steps+["wait 640"], vars_=flags, party=party, lead=lead,
                              lv=lv, choice=choice, extra=args, quiet=True, hidden=True, fast=True,secs=355)
    src = Path(playbot.TOOL)/target
    try:
        assert not late,case
        rows,log = read_result(case)
        if save:
            assert "[DINNER-SAVE]" in log
            (OUT/name/"state.bin").write_bytes(src.read_bytes())
        return rows, log
    finally:
        if save and src.exists(): src.unlink()


def reload_game(seed, case, steps, save=None, mid="M511", choice="1", extras=()):

    import playbot
    payload = (OUT / ("histories_" + seed) / "state.bin").read_bytes()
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




def action(x,z,ms):
    return [f"face {x} {z}","wait 350","hold z 116",f"wait {ms}",CHECK]


START=["wait 2260",CHECK]
HOST=["talkto 52 34","wait 4600",CHECK]
KAFU=["goto 48 40 7600","goto 48 44 6100","shot @name_before",*action(48,46,15900)]
NISHI=["goto 52 44 6100","shot @name_after",*action(52,46,10700)]

BACK=["goto 56 39 8000","goto 55 24 9000","goto 52 7 14500","untilmap M563 22000","wait 1960",CHECK,
      "goto 74 39 8900","untilmap M511 26100","wait 1700",CHECK,"goto 54 30 13400"]
BANNER=["goto 49 35 9200","goto 28 35 10600","goto 28 42 9800","wait 4220",
        "goto 28 46 8100","face 28 48","wait 350","hold z 116","wait 6470",
        "goto 30 43 9400","face 32 43","wait 350","hold z 116","until G497 14400","wait 1680",CHECK]
HOSTAGAIN=["goto 54 35 9100","goto 54 34 4900",*action(52,34,2780)]


def engine(case):
    if case=="invite":
        return run(case,[*START,*HOST,*action(52,34,3940),*action(52,34,5430)],hour=14,choice="1,0,1,0,0",save=case)
    if case=="speech":
        return reload_game("invite",case,[*KAFU],save=case,choice="0")
    if case=="choice":
        return reload_game("speech",case,[*NISHI,*HOSTAGAIN],save=case,choice="2")
    if case=="west":
        return reload_game("choice",case,[*HOSTAGAIN,*BANNER])
    if case in ("cousin","uncle","joruri"):
        alt=case=="uncle"
        opts=dict(lead="P132",party="P103",flags=BASE+",G293=7,G294=2") if alt else {}
        return run(case,[*START,*HOST,*KAFU,*NISHI,*HOSTAGAIN],hour=22 if alt else 20,
                   choice="0,"+str(("joruri","uncle","cousin").index(case)),**opts)
    if case=="leave":
        return run(case,[*START,*KAFU,*BACK,*HOSTAGAIN],hour=40.6,choice="0",
                   flags=BASE+",G1795=1,G1227=383",x=49,z=38,save=case)
    if case=="resume":
        return reload_game("leave",case,["goto 52 40 8600",*NISHI,*BANNER],choice="1")
    if case=="old":
        return run(case,[*START,*NISHI,*action(52,46,10800)],hour=49.5,choice="1,0,0",
                   flags=BASE.replace(",G490","")+",G1795=2,G1227=384",x=52,z=40)
    if case=="legacy":
        return run(case,[*START,*HOST,*BANNER],hour=17,flags=BASE+",G495,G496",choice="1")
    raise KeyError(case)


def verify(case,rows,log):
    # The count, both gates, selected history and compass must all agree
    # across the live scene and the second visit.
    assert all(len(r)==16 for r in rows)
    phases={
        "invite":"0001","speech":"12","choice":"200","west":"000",
        "cousin":"01200","uncle":"01200","joruri":"01200",
        "leave":"12222","resume":"200","old":"220","legacy":"000",
    }
    assert "".join(r[1] for r in rows)==phases[case],(case,rows)
    team=re.findall(r"\[DINNER-TEAM\] (.*)",log)
    assert len(team)==len(rows) and len(set(team))==1,team
    if case=="uncle": assert team[0].startswith("-P132-P103 ")
    cast=iter(re.findall(r"\[DINNER-CAST\] (.*)",log))
    for r in rows:
        mid,step=r[0],int(r[1])
        done=bool(int(r[4]))
        assert r[4]==r[5]
        assert int(r[2])==3+int(done and case in ("cousin","choice","west"))
        assert int(r[3])==int(done and case!="legacy")
        assert int(r[14])==(7 if case=="uncle" else 0)
        assert int(r[15])==int(case!="old")
        assert not (step and done)
        if step: assert int(r[7])==382+step
        elif case=="legacy" or r[6]=="1" or not done: assert r[7]=="51"
        else: assert r[7]=="385"
        if mid=="M511":
            assert next(cast)==("1 1 1 1 1" if step else "0 0 0 0 0")
            goal=("14.0","21.0") if done and r[6]=="0" else [
                ("26.0","17.0"),("24.0","23.0"),("26.0","23.0")][step]
            assert r[8]=="M511" and tuple(r[9:11])==goal,r
    assert next(cast,None) is None
    assert int(rows[-1][6])==int(case in ("west","resume","legacy"))
    if case=="invite":
        assert 14.<=float(rows[2][13])<14.5 and 19.<=float(rows[-1][13])<19.5
        assert "CHOICE 1: Not yet." in log and "CHOICE 1: Come back later." in log
    if case=="leave":
        assert [r[0] for r in rows]==["M511","M511","M563","M511","M511"]
        assert 40.5<=float(rows[0][13])<41. and 43.<=float(rows[-1][13])<44.
        assert "CHOICE 0: Wait until 7 pm." in log
    if case=="old": assert 49.5<=float(rows[1][13])<50. and 67.<=float(rows[-1][13])<68.
    if case in ("west","resume","legacy"):
        assert log.count("MSG Akodo Toturi: Not without proof.")==1
        assert "MSG Lion general: The Crane spy! Arrest her!" in log
    if case in ("invite","speech","choice","leave"):
        assert "[DINNER-SAVE] M511" in log
    if case in ("speech","choice","west","resume"):
        assert "LOADSAVE done on M511" in log
    beats=re.findall(r"\[DINNER-BEAT\] (\w+)",log)
    if "1" in phases[case] and "2" in phases[case]:
        for shot in ("guests","rise","kafu","quiet","tea","cup"): assert beats.count(shot)==1,beats
        assert log.count("MSG Akodo Kafu: ")==5
        assert log.count("MSG : Akodo Nishi sets her cup down very carefully.")==1
        for beat in ("tea","cup"):
            hand=list(map(float,re.search(r"\[DINNER-HANDS\] "+beat+r" (.*)",log)[1].split()))
            if beat=="tea":
                assert hand[1]>5.46 and max(abs(v-w) for v,w in zip(hand,hand[3:]))<.02
            else: assert hand[:3]==[26.,5.43,22.57] and hand[5]>22.74
    else: assert "MSG Akodo Kafu: " not in log
    answer={"cousin":"hush","uncle":"smile","joruri":"glance","choice":"hush","resume":"smile","old":"glance"}
    assert log.count("MSG : Got a Jade Flesh-cutter Arrow.")==int(case in answer)
    if case in answer:
        assert [b for b in beats if b in ("glance","hush","smile")]==[answer[case]],beats
        for shot in ("turn","tell","arrow","take"): assert beats.count(shot)==1
        for shot in ("turn","tell","arrow","take"):
            floor=list(map(float,re.search(r"\[DINNER-FLOOR\] "+shot+r" (.*)",log)[1].split()))
            assert min(floor[1:3])>5. and max(floor[1:3])<5.12,(shot,floor)
            if shot=="arrow":
                give=list(map(float,re.search(r"\[DINNER-HANDS\] arrow (.*)",log)[1].split()))[3:]
                assert sum((a-b)**2 for a,b in zip(floor[3:],give))<.05**2,(floor,give)
        assert ("Honor +1" in log)==(answer[case]=="hush")
    if case in ("cousin","uncle","joruri"):
        assert rows[-2][:11]==rows[-1][:11]
        assert 0.<=float(rows[-1][13])-float(rows[0][13])<1.
        assert "MSG Hostess: Welcome to Winter Court" in log


def commands(data):
    if isinstance(data,dict):
        if "cmd" in data: yield data
        for child in data.values(): yield from commands(child)
    elif isinstance(data,list):
        for child in data: yield from commands(child)


class History(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps={"M511":json.loads((PROJECT/"data/map.json").read_bytes())["M511"]}
        cls.gvars=json.loads((PROJECT/"data/gvar.json").read_bytes())
        cls.hall=cls.maps["M511"]["event"]
        cls.invite=cls.hall["#11#"]["page"][2]
        cls.speech=cls.hall["#113#"]["page"][1]
        cls.answer=cls.hall["#114#"]["page"][1]

    def test_regeneration(self):
        import stage_quests,gen_maps
        data,g=deepcopy(self.maps),deepcopy(self.gvars)
        story.apply(data,g)
        story.apply(data,g)
        self.assertEqual(data,self.maps)
        self.assertEqual(g,self.gvars)
        with self.assertRaises(ValueError): story.apply(data,{"G1795":{}})
        _,hall=gen_maps.make("M511")
        stage_quests.retain_coast("M511",hall.ev,self.maps["M511"])
        story.apply({"M511":{"event":hall.ev}},g)
        for i in (11,*story.CAST):
            k=f"#{i}#"
            self.assertEqual(hall.ev[k],self.hall[k])
        self.assertEqual(list(commands(hall.ev["#121#"])).count(story.obj(51)),1)
        for n in story.CAST:
            broken=deepcopy(data)
            key=f"#{n}#"
            del broken["M511"]["event"][key]
            with self.assertRaises(ValueError): story.apply(broken,g)
            with self.assertRaises(ValueError): story.retain({key:{}},data["M511"])

    def test_choices(self):
        self.assertEqual(self.invite["reqs"],story.ACTIVE)
        c=list(commands(self.invite))
        menu=next(x for x in c if x.get("text0")=="Begin.")
        self.assertEqual(menu["text1"],"Not yet.")
        self.assertFalse(menu["cmdblocks"][1])
        self.assertTrue(next(x for x in c if x.get("text")=="Tonight: the history dinner.")["rtKeepClock"])
        for i,p in enumerate((self.invite,self.speech,self.answer)):
            wait=next(x for x in commands(p) if x.get("text0")=="Wait until 7 pm.")
            self.assertFalse(wait["cmdblocks"][1])
            if i: self.assertEqual(p["reqs"],story.ACTIVE+[story.flag(story.STEP,i)])
        self.assertIn(story.obj(383),c)
        self.assertIn(story.obj(384),list(commands(self.speech)))
        speech=[x for x in commands(self.speech) if x.get("name")=="Akodo Kafu"]
        self.assertEqual(len(speech),5)
        self.assertEqual(speech[-1]["text"],"He simply did it where no one could see.")
        only=list(commands(self.answer))
        reply=next(x for x in only if "text2" in x)
        self.assertEqual([reply[f"text{i}"] for i in range(3)],[
            '"Matsu Joruri at Sorrow\'s Path."','"My uncle\'s quietest victory."','"The day my cousin started a war."'])
        honor=dict(cmd="cmd_compute",lvar="G060",op="+=",rvar=1)
        self.assertEqual([[x for x in commands(a) if x["cmd"]=="cmd_compute"] for a in reply["cmdblocks"]],
                         [[],[],[honor]])
        for reply_path,act in zip(reply["cmdblocks"],("glance","smile","hush")):
            self.assertEqual(reply_path[:4],story.play("tell",1240)+story.play(act,1210))
        all_steps=list(commands([self.invite,self.speech,self.answer]))
        self.assertEqual([(x["itemid"],x["num"]) for x in all_steps if x["cmd"]=="cmd_itemop"],[("I156",1)])
        for cmd in [honor,story.obj(385),story.setv("G495"),story.setv("G496"),story.setv(story.STEP,0)]:
            self.assertEqual(only.count(cmd),1)
            self.assertEqual(all_steps.count(cmd),1)
        self.assertEqual([x for x in only if x.get("lvar") in ("G495","G496")],
                         [story.setv("G496"),story.setv("G495")])

    def test_cast_and_compass(self):
        for n,(model,x) in story.CAST.items():
            a=self.hall[f"#{n}#"]
            self.assertEqual((a["mdlid"],a["pos"]),(model,[x,10,46,2]))
            self.assertEqual(a["page"][0]["reqs"],story.SUPPER)
            self.assertEqual(a["page"][0]["trigger"],0)
        data=(PROJECT/"plugin/rokugan/RokuganMarkerData.sk").read_text(encoding="utf-8")
        for row in story.markers(): self.assertEqual(data.count(json.dumps(row)),1)
        for line in data.splitlines():
            if '"G1795"' in line: self.assertNotIn('"W"',line)
        banner=self.hall["#17#"]["page"][0]["cmdblock"][0]
        self.assertEqual(banner["reqs"],[story.flag("G497",False),story.flag("G495")])
        self.assertIn(story.obj(390),list(commands(banner)))
        self.assertIn(story.obj(51),list(commands(self.hall["#121#"])))


if __name__=="__main__":
    if sys.argv[1:2]==["--engine"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): engine(case)
    elif sys.argv[1:2]==["--verify"]:
        for case in (CASES if sys.argv[2]=="all" else sys.argv[2:]): read_result(case)
    else: unittest.main()
