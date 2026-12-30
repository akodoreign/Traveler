"""Gusai's challenge and the weapon rack. The save command remains contiguous."""
from copy import deepcopy
from kudo_staging import code

BEATS=((0,"tent"),(1,"charge"),(2,"cousin"),(3,"reply"),(5,"end"),
       (6,"blade"),(7,"sold"),(8,"eats"))


def cue(k):
    return code('::Rokugan.lionChallenge("'+k+'");')


def body(room):
    return room["event"]["#21#"]["page"][1]["cmdblock"]


def original(room):
    result=deepcopy(room)
    b=body(result)
    for i,(j,k)in reversed(list(enumerate(BEATS))):
        assert b.pop(i+j)==cue(k)
    command=b[5]["cmdblocks"][0][0]["cmdblocks"][1]
    assert command.pop(4)==cue("end")and command.pop(2)==cue("hold")and command.pop(0)==cue("command")
    take,leave=b[9]["cmdblocks"]
    assert take.pop(1)==cue("end")and take.pop(0)==cue("take")and leave.pop(0)==cue("end")
    return result


def stage(maps):
    if "M274" not in maps:return
    b=body(maps["M274"])
    if b[0]==cue("tent"):return
    assert b[5]["reqs"][0]["lvar"]=="G499" and "Obsidian"in b[8]["text"]
    command=b[5]["cmdblocks"][0][0]["cmdblocks"][1]
    assert command[2]["lvar"]=="G559"
    command[:2]=[cue("command"),command[0],cue("hold"),command[1],cue("end")]
    take,leave=b[9]["cmdblocks"]
    assert take[1]["itemid"]=="I162"and not leave
    take[:0]=[cue("take"),cue("end")]
    leave.append(cue("end"))
    for j,k in reversed(BEATS):b.insert(j,cue(k))
