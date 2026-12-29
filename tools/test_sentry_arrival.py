"""First crossing and interrupted returns on the old camp lane."""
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


def route(k):
    entry="G352,G379,G353=1"
    crew="P102,P103,P104,P105,P106,P107,P124"
    passage=["hold right 815","wait 8270",TRACE]

    history="G332,G302,G333,G334,G303,G335,G338,G309,G310,G339,G312,G313,G341,G343,G344,G345,G329,"
    if k in ("road","tracked"):
        goal=",G1244=8" if k=="tracked" else ""
        return ("M214",25,20),passage,"",True,21.1,"P100",history+entry+goal,[]
    if k in ("west","east","flank"):
        west=k=="west"
        state=",G380" if k!="flank" else ""
        return ("M214",51 if west else 83,20),["hold right 1000",
                "until "+("G354" if west else "G355")+" 102000","wait 5210",TRACE],"",True,21.1,crew,history+entry+state,[]
    if k=="join":
        return ("M214","visit_west"),["warp M214 83 20","wait 820",TRACE,
                "hold right 1000","until G355 102000","wait 5300",TRACE],"",True,None,"","",[]
    if k=="ordinary": return ("M214",25,20),passage,"",True,21.1,"P100",entry,[]
    if k=="later":
        return ("M214","fires_vacant"),["warp M214 25 20","wait 1310",TRACE,*passage],"",True,None,"","",[]
    # The second sentry is a zero-positive-condition goal. A fictitious
    # unplayed graduation would legitimately take priority over this goal.
    delta={"watch":",G332,G302,G333,G334,G303,G335,G338,G309,G310,G339,G354","advised":",G354,G355,G356=1","ridge":",G354,G355,G356=2,G357,G1227=26"}
    extras=[]
    if k=="advised":
        extras=["warp M214 124 23","wait 1600","face 124 25","wait 770",TRACE,"hold z 85","wait 11940",TRACE]
    return ("M214",25,20),passage+extras,"",True,21.1,crew,entry+delta[k],[]


def verify(k):
    s=(OUT/("visit_"+k)/"log.txt").read_text(errors="replace")
    rows=re.findall(r"^\[CAMP\] check (.+)$",s,re.M)
    trace=re.findall(r"^\[FIRE\] (.+)$",s,re.M)
    print(k,*rows,*trace,sep="\n",flush=True)
    assert rows and trace and s.count("BOT finished")==1
    assert not re.search(r"AN ERROR|BOT evalf .* threw|BOT jump|BOT STUCK|NOT reached|\(auto\):|EventRunner ERROR",s)
    assert s.count("Two armies, one meadow")==s.count("peels away")==int(k in ("ordinary","road","tracked"))
    assert all(" E0 " in line for line in rows)

    if k in ("road","tracked"):
        assert " G1111100000 " in rows[-1] and "0P101 X0 " in rows[-1] and " HP100" in rows[-1]
        if k=="tracked":
            assert all(" F101 18.000 12.000" in line for line in trace)
        else:
            assert " F214 15.500 10.000" in trace[0] and " F214 28.000 10.000" in trace[-1]
        return
    if k in ("west","east","join","flank"):
        assert all("0P1011P1022P1033P1044P1055P1066P1077P124 X0" in line for line in rows)
        assert " G1111"+{"west":"110000","east":"101000","flank":"001000","join":"111000"}[k]+" " in rows[-1]
        if k=="west":
            assert " F214 28.000 10.000" in trace[0] and " F214 44.000 10.000" in trace[-1]
        else:
            if k=="join":assert " F214 44.000 10.000" in trace[0]
            if k=="east":assert " F214 28.000 10.000" in trace[0]
            assert " F214 56.500 12.500" in trace[-1]
        return
    if k=="ordinary":
        assert " G1111100000 " in rows[-1] and "0P101 X0 " in rows[-1] and " HP100" in rows[-1]
        return
    assert all("0P1011P1022P1033P1044P1055P1066P1077P124 X0" in line for line in rows)
    assert all(" G11110" in line and " H-" in line for line in rows)
    assert not any("F214 15.500 10.000" in line for line in trace)
    assert " F214 44.000 " in trace[-1] if k=="watch" else " F215 28.000 " in trace[-1]
    if k=="advised":
        assert "D134 " in str(trace) and " F214 62.000 " in trace[0]
        assert s.count("Hiruma Goro: ")==s.count("Objective: the ridge, before dawn.")==1


class SentryPosition(unittest.TestCase):
    def test_eligibility(self):
        import gen_maps, crane_camp as c, itertools
        from copy import deepcopy
        raw=deepcopy(gen_maps.border_camp_night()[1].ev)
        c.night(raw)
        installed=json.loads((PROJ/'data/map.json').read_bytes())['M214']['event']
        v=c.check(installed,4)[0]["reqs"]
        self.assertEqual(v,c.check(raw,4)[0]["reqs"])
        for a,b,d,e,f,g,h in itertools.product((0,1),repeat=7):
            fields=dict(zip("G380 G352 G354 G355 G356 G357 G358".split(),[a,b,d,e,2*f,g,h]))
            self.assertEqual(b and not any([a,d,e,f,g,h]),
                             all(r['op']=='==' and fields[r["lvar"]]==r["rvar"] for r in v))
        self.assertEqual(c.touch(installed,4)[-1],c.setv("G380"))


def engine(k):
    name="visit_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("visit_"+uuid.uuid4().hex+".bin")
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

if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
