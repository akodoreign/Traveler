"""The four sealed-stack paper spirits."""
from copy import deepcopy
from pathlib import Path
import json
import re
import sys
import unittest
import uuid

import playbot
from test_garden_night import OUT, PROJ, SAVE

BASE=("G060=12,G300,G301,G321,G362,G385,G386,G388,G389,G390,G391,G392,G393,G394,G395,"
      "G396,G399,G400,G401,G402,G403,G414,G415,G417,G418,G1227=234")
TRACE="evalf "+str(Path(__file__).resolve().with_suffix(".sk"))


def route(k):
    def start(wing,x,z,commands,flags="",answers="",party="",extras=None):
        return ("M233" if wing else "M232",x,z),commands,answers,True,13.1,party,flags,extras or []
    leave=k in ("flee","east")
    direction="left" if k=="east" else "right"
    steps=["hold "+direction+" 1230"]+(["wait 37000"] if leave else ["until G419 158000","wait 4300"])+[TRACE]
    if k=="again":
        return ("M232","flee"),steps,"",True,None,"","",[]
    if k=="past":
        return ("M232","stock_paper"),["hold right 1720",TRACE],"",True,None,"","",[]
    if k in ("win","away","ally","late") or leave:
        flags=("G1226" if leave else "") or ("G420,G425,G434,G1207,G1227=220" if k=="late" else "")
        return start(False,28.7 if k=="east" else 16,15,steps,flags,party="P101,P102,P103" if k=="ally" else "P100,P102,P103" if k not in ("away","late") else "P102,P103,P107",
                     extras=["stacks_retreat"] if leave else [])
    raise ValueError(k)


def engine(k):
    name="shelf_"+k
    start,commands,answers,save,hour,party,flags,extras=route(k)
    path=Path("tmp")/("shelf_"+uuid.uuid4().hex+".bin")
    args=[name,"encinc 0",*extras]
    steps=["wait 7770",TRACE,"shot @name_entry",*commands,"wait 1210",TRACE,"shot @name_end"]
    if save:
        args.append("wicketsave "+path.as_posix()+" 1")
        steps.append(SAVE)
    v=BASE+(","+flags if flags else "")
    slot=None
    if len(start)==2:
        dest,seed=start
        data=(OUT/("shelf_"+seed)/"state.bin").read_bytes()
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
                 vars_=v,choice=",".join(answers),lead="P104" if k in ("away","late","ally")else"P101",lv="82",party=party,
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


def verify(k):
    folder=OUT/("shelf_"+k)
    log=(folder/"log.txt").read_text(errors="replace")
    lines=[s for s in log.splitlines() if s.startswith(("[STACK]","[STACK-CAM]","[STACK-GOAL]","FORCE END","[RT] MSG"))]
    print(k,*lines,sep="\n",flush=True)
    assert "BOT finished" in log and "BOT jump" not in log and "(auto)" not in log
    states=[s for s in lines if s.startswith("[STACK] ")]
    assert len(states)>=3
    last=states[-1]
    if k=="past":
        assert " G11" in last and "[STACK-CAM]" not in log
        return
    assert log.count("The library's guarding itself.")==int(k not in ("away","late"))
    assert log.count("Paper stirs on the shelves")==1
    assert log.count("[STACK-CAM] rise1350 1 ")==1
    if k in ("flee","east"):
        assert "[STACK-ESCAPE]" in log and re.search(r"FORCE END\.+ 0",log)
        assert " G1000000 " in last and " V1110 " in last
    else:
        assert " G11" in last and " V0000 " in last
        if k=="late":assert " O220 " in last
    assert " I0/0 " in last


if __name__=="__main__":
    for k in sys.argv[2:]:
        (engine if sys.argv[1]=="--engine" else verify)(k)
