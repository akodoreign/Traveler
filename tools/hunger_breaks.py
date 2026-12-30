"""The two sides of the last duel in the water."""
from copy import deepcopy
from kudo_staging import code

STEPS=((1,"alone"),(1,"roar"),(2,"knees"),(2,"eyes"),(3,"first"),(5,"firm"),
       (6,"sorry"),(7,"end"),(8,"fall"),(9,"tears"),(10,"shore"),(11,"end"))


def body(room):
    return room["event"]["#11#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


def cue(k):
    return code('::Rokugan.hungerBreaks("'+k+'");')


def original(room):
    old=deepcopy(room)
    b=body(old)
    for i,(j,k)in reversed(list(enumerate(STEPS))):
        assert b.pop(i+j)==cue(k)
    return old


def stage(maps):
    if "M276"not in maps:return
    b=body(maps["M276"])
    if b[1]==cue("alone"):return
    assert b[0]["lvar"]=="G582"and b[7]["gid"]==75 and "armies stand down"in b[11]["text"]
    for j,k in reversed(STEPS):b.insert(j,cue(k))
