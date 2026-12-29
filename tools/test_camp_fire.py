"""Uji's tent and Yakamo's fire. Test each half independently."""
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE="G060=12,G300,G301,G321,G346,G347,G348,G371,G377,G378,G351,G1649,G1660,G1227=25"
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))

SENTRY="G352,G379,G353=1,G380,G354,G355"


def route(k):
    def fresh(steps,flags=SENTRY,party="P100",choice="",x=113,z=23.29):
        return ("M214",x,z),steps,choice,True,20.1,party,flags,[]
    def load(seed,steps,choice="",dest="M214"):
        return (dest,seed),steps,choice,True,None,"","",[]
    counsel=["face 113 25","wait 725",TRACE,"hold z 78","wait 9240",TRACE,"shot @name_instruction"]
    walk=["goto 119.8 21 5700","goto 124 23 6800","wait 704","shot @name_fire"]
    fire=["face 124 25","wait 792",TRACE,"hold z 83","wait 11770",TRACE]
    together=SENTRY.replace("G353=1","G353=2")
    if k in ("witness","argue","letter","hearsay","senior","challenge","stranger","special"):
        party="P123" if k in ("letter","hearsay","senior","challenge")else "P100"
        choice="0" if k in ("argue","letter","challenge","stranger") else "1"
        flags=(together if k in ("senior","challenge","stranger","special") else SENTRY)
        if k=="hearsay":flags+=",G348=0"
        return fresh([*counsel,*walk,*fire],flags,party,choice)
    if k in ("runner","chief"):
        # Close approach from the road, the reverse side and Uji, including
        # the straight sight line that formerly stopped on the messenger.
        steps=[]
        for x,z,tx,tz in ((123.58,18.50,124,23),(123.7,30.4,124,26.8),(118,24.6,122.3,25)):
            steps.extend([f"warp M214 {x} {z}","wait 1104",f"goto {tx} {tz} 3900","face 124 25","wait 578",TRACE])
        steps.extend(["warp M214 124 23","wait 1340",*fire])
        return fresh(steps,(SENTRY if k=="runner" else together)+",G356=1","P100")
    if k=="proposal":
        return load("camps_other",["warp M214 113 23.29","wait 1560",*counsel],"1")
    if k=="advice":
        return load("fires_proposal",counsel)
    if k=="received":
        return load("fires_proposal",[*walk,*fire])
    if k=="repeat":
        return load("fires_received",[*fire,"warp M214 113 23.29","wait 2090",*counsel])
    if k=="unspoken":
        return fresh(fire,together+",G356=1","P100","",124,23)
    if k=="vacant":
        return fresh(fire,SENTRY+",G380=0,G356=2","P102,P103,P104,P105,P106,P107,P124","",124,23)
    if k in ("absent","paid","competing","called"):
        flags=SENTRY+",G356=1"
        if k=="competing":flags+=",G1244=8"
        if k=="paid":flags+=",G357,G1227=26"
        return fresh(fire,flags,"P102,P101" if k=="called" else "P100","",124,23)
    if k=="west":
        return load("fires_proposal",["warp M214 4.7 20","wait 1290","hold left 572",
            "untilmap M210 34000","wait 3980",TRACE])
    if k=="again":
        return load("fires_west",["warp M217 19 10","wait 2740","goto 19 14 5500","face 19 16",
            "wait 850",TRACE,"hold z 95","wait 4120","face 19 16","wait 880",TRACE,
            "hold z 80","untilmap M214 25000","wait 4140",TRACE,
            "warp M214 113 23.29","wait 1890",*walk,*fire],dest="M210")
    if k=="ridge":
        return load("fires_proposal",["warp M214 156 20","wait 810","hold right 490","wait 3030",TRACE])
    raise ValueError(k)



def engine(k):
    name="fires_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("fires_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/seed/"state.bin").read_bytes()
        assert len(data)>1024
        mid,x,z,v,party="M903",17,11,"G000",""
        steps[:0]=["untilmap "+dest+" 35000","wait 8500"]
        folder=Path(playbot.TOOL)/"savedata"
        folder.mkdir(exist_ok=True)
        slot=next(folder/f"save{n:03d}.bin" for n in range(90,97) if not (folder/f"save{n:03d}.bin").exists())
        args.append("loadsave "+slot.stem[4:7])
        with slot.open("xb") as f:f.write(data)
    else:
        mid,x,z=start
        args.append("clock "+str(hour))
    try:
        _,late=playbot._launch(name,mid,x,z,[s.replace("@name",name) for s in steps]+["wait 850"],
                 vars_=v,choice=",".join(answers),lead="P104" if k in ("absent","called") else "P101" if k=="vacant" else "P101",lv="82",party=party,
                 hidden=True,laptop=True,quiet=True,fast=True,extra=args,secs=401)
        assert not late
        if save:
            p=Path(playbot.TOOL)/path
            b=p.read_bytes()
            assert len(b)>1024
            p.unlink()
    finally:
        if slot:
            assert slot.read_bytes()==data
            slot.unlink()
    if save:(OUT/name/"state.bin").write_bytes(b)
    verify(k)




class TestCampFire(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ev=json.loads((PROJ/"data/map.json").read_bytes())["M214"]["event"]

    def test_old_answers(self):
        import camp_fire as f
        old,fire=(f.check(self.ev,i) for i in (15,134))
        self.assertEqual(old[2]["reqs"],[f.flag("G356",1,">=")])
        self.assertEqual(old[2]["cmdblocks"][0][-1],f.RET)
        self.assertNotIn(f.setv("G357"),old)
        keys=[b[-1] for b in old[9]["cmdblocks"][1][0]["cmdblocks"]]
        self.assertEqual(keys,[f.setv("G356",2),f.setv("G356",1)])
        self.assertEqual(old[9]["cmdblocks"][0][-1],f.setv("G356",1))
        self.assertNotIn('"G356"',json.dumps(fire))
        self.assertEqual(fire.count(f.setv('G357')),1)
        self.assertTrue(fire.index(f.setv('G357'))>fire.index(f.beat("done")[0]))

    def test_visibility(self):
        import camp_fire as f
        def seen(n,v):
            return any(all({"==":v[t["lvar"]]==t["rvar"],"!=":v[t["lvar"]]!=t["rvar"],
                            ">=":v[t["lvar"]]>=t["rvar"]}[t["op"]] for t in p["reqs"])
                       for p in self.ev[f"#{n}#"]["page"])
        import itertools
        for approach,a,b,met,split in itertools.product((False,True),(0,1,2),(False,True),(False,True),(1,2)):
            v={"G355":approach,"G356":a,"G357":b,"G380":met,"G353":split}
            on=bool(approach and a and not b)
            direct=not met or split==2
            self.assertEqual([seen(n,v) for n in (134,135,136)],[on,on and direct,on and not direct])
        self.assertEqual(self.ev["#3#"]["page"][-1]["reqs"],f.ACTIVE)

    def test_generation(self):
        from copy import deepcopy
        import camp_fire as f, gen_maps, crane_camp as c
        originals=deepcopy(gen_maps.border_camp_night()[1].ev)
        for ev in (originals,deepcopy(self.ev)):
            c.night(ev)
            f.stage({"M214":{"event":ev}})
            prior=deepcopy(ev)
            f.stage({"M214":{"event":ev}})
            self.assertEqual(ev,prior)
            for k in (15,134):
                self.assertEqual(f.check(ev,k),f.check(self.ev,k))
            ev["#136#"]["pos"][0]+=1
            with self.assertRaises(ValueError):
                f.stage({"M214":{"event":ev}})


def verify(k):
    s=(OUT/("fires_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[CAMP\] check (.+)$",s,re.M)
    view=re.findall(r"^\[FIRE\] (.+)$",s,re.M)
    print(k,*rows,*view,sep="\n",flush=True)
    assert rows and view and len(rows)==len(view)
    assert s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert all(" E0 " in a for a in rows)
    answered=k in ("witness","argue","letter","hearsay","senior","challenge","stranger","special","proposal")
    resolved=k in ("witness","argue","letter","hearsay","senior","challenge","stranger","special",
                   "received","unspoken","vacant","competing","called","again","runner","chief")
    report=k in ("witness","argue","letter","hearsay","received","competing","called","again","runner")
    if k in ("runner","chief"):
        assert len(view)==7 and all(" D134 " in v for v in view[1:5]),view
    assert s.count("buckling armour.")==s.count("[RT] CHOICE ")==int(answered)
    assert s.count("Later, by the fire")==int(report)
    assert s.count("didn't hear enough")==int(k=="hearsay")
    assert s.count("Objective: the ridge, before dawn.")==int(resolved)
    assert s.count("Bring Rensei to the campfire.")==int(k=="absent")
    assert s.count("Hida Yakamo - young, blunt")==int(resolved)
    if k in ("proposal","advice","ridge"):assert " F214 62.000 12.500" in view[-1]
    if k in ("absent","competing","paid","repeat"):assert " F214 62.000 12.500" not in str(view)
    if resolved:
        assert " O26 " in rows[-1] and " B1 " in view[-1]
        assert " A0 " in view[-1] and " V00 " in view[-1]
        assert (" D134 " in str(view)) and (" V01 " if report else " V10 ") in str(view)
    if k in ("received","proposal","again"):assert "0P1012P1023P103 X0" in rows[-1]
    if k=="again":
        assert "peels away" not in s
        assert s.count("You need me after all")==s.count("The conference is tonight.")==1
        assert sum("M217 " in v and " D6 " in v for v in view)==2
    if k=="west":assert "M210" in rows[-1] and "1P100" in rows[-1]
    shots=re.findall(r"^\[FIRE-CAM\] (\w+) ",s,re.M)
    expected=(["buckle740","buckle1360","debate601"] if answered else [])
    if resolved:
        expected+=["bank890"]+(["message875","read1060"] if report else ["yakamo799","answer608"])
    assert shots==expected,(shots,expected)


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
