"""Matsu Tadanobu's supper only on the confrontation page."""
from copy import deepcopy
from kudo_staging import code

BEATS=((0,"alone"),(1,"welcome"),(2,"yours"),(3,"coast"),(4,"niece"),(5,"north"),
       (6,"told"),(7,"stops"),(8,"blue"),(10,"moved"))
RETIRE=((2,"gone"),(3,"end"))
KEEP=((3,"end"),)


def cue(k):
    return code('::Rokugan.picnicSiege("'+k+'");')


def body(room):
    return room["event"]["#28#"]["page"][1]["cmdblock"]


def edit(b,path,remove):
    if remove:
        for i,(j,k) in reversed(list(enumerate(path))):
            assert b.pop(i+j)==cue(k)
    else:
        for j,k in reversed(path):b.insert(j,cue(k))


def original(room):
    result=deepcopy(room)
    b=body(result)
    edit(b,BEATS,True)
    leave,stay=b[11]["cmdblocks"]
    edit(leave,RETIRE,True)
    edit(stay,KEEP,True)
    return result


def stage(maps):
    if "M274" not in maps:return
    b=body(maps["M274"])
    if b[0]==cue("alone"):return
    assert "lacquered tray" in b[0]["text"] and "stops eating" in b[7]["text"]
    leave,stay=b[11]["cmdblocks"]
    assert leave[3]["lvar"]=="G1676" and stay[3]["lvar"]=="G1677"
    edit(leave,RETIRE,False)
    edit(stay,KEEP,False)
    edit(b,BEATS,False)
