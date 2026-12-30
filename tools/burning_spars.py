"""Wave four. Leave the ford's trigger, speaker and battle on their original commands."""
from copy import deepcopy
from kudo_staging import code

STEPS=((1,"blaze"),(1,"float"),(2,"order"),(3,"push"),(3,"end"))


def body(room):
    return room["event"]["#8#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


def cue(k):
    return code('::Rokugan.burningSpars("'+k+'");')


def original(room):
    old=deepcopy(room)
    b=body(old)
    for i,(j,k)in reversed(list(enumerate(STEPS))):
        assert b.pop(i+j)==cue(k)
    return old


def stage(maps):
    if "M276"not in maps:return
    b=body(maps["M276"])
    if b[1]==cue("blaze"):return
    assert b[0]["lvar"]=="G565" and b[3]["gid"]==73
    for j,k in reversed(STEPS):b.insert(j,cue(k))
