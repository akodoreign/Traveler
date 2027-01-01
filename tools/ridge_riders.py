"""The three Iron Cranes ride out. The existing battle counts those released."""
from copy import deepcopy

import crane_camp as camp


POINTS={3:("ride",),4:("watch","plea"),5:("answer",),6:("end",),
        13:("free",),14:("gone",),15:("end",)}


def cue(key):
    return camp.code(f'::Rokugan.ridgeRiders("{key}");')


def rebuild(room,enable):
    rows=camp.touch(room["event"],7)
    plain=[row for row in rows if not row.get("code","").startswith("::Rokugan.ridgeRiders(")]
    assert plain[2]["reqs"]==camp.SPLIT+[camp.flag("G380")]
    assert plain[3]["text"].startswith("Dawn. Three Daidoji generals")
    assert plain[4]["name"]=="Daidoji general" and plain[5]["name"]=="Kakita Rensei"
    assert "Suki" in plain[6]["text"] and plain[7]==camp.code("::Rokugan.craneDawn();")
    assert plain[8]["gid"]==35 and plain[8]["losefunc"]==0
    assert plain[9]["cmdblocks"][1][0]==camp.code("::Rokugan.craneRetry();")
    assert plain[12]==camp.setv("G358")
    assert plain[13]["reqs"]==[{"lvar":"G360","op":">=","rvar":3}]
    assert plain[14]["text"]=="On the ridge, the woman in white is gone."
    assert plain[15]["cmd"]=="cmd_screenfxon"
    staged=[]
    for i,line in enumerate(plain):
        staged.extend(cue(name) for name in POINTS.get(i,()))
        staged.append(line)
    assert rows in (plain,staged)
    rows[:]=staged if enable else plain


def stage(maps):
    if "M215" in maps:
        rebuild(maps["M215"],True)


def original(room,mid):
    old=deepcopy(room)
    if mid=="M215":
        rebuild(old,False)
    return old
