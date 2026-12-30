"""Wave five. The answer arrives only when Shizue was across the river."""
from copy import deepcopy
from kudo_staging import code

STEPS=((1,"dread"),(2,"hold"),(3,"end"),(4,"lift"),(5,"end"))


def body(room):
    return room["event"]["#9#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


def cue(k):
    return code('::Rokugan.fifthWave("'+k+'");')


def original(room):
    old=deepcopy(room)
    b=body(old)
    for i,(j,k)in reversed(list(enumerate(STEPS))):
        assert b.pop(i+j)==cue(k)
    d=b[5]["cmdblocks"][0]
    assert d.pop(2)==cue("end")and d.pop(0)==cue("answer")
    return old


def stage(maps):
    if "M276"not in maps:return
    b=body(maps["M276"])
    if b[1]==cue("dread"):return
    assert b[0]["lvar"]=="G566"and b[3]["gid"]==74 and b[5]["reqs"][0]["rvar"]==3
    d=b[5]["cmdblocks"][0]
    assert d[1]["playerid"]=="P103"and d[2]["playerid"]=="P130"
    d[:1]=[cue("answer"),d[0],cue("end")]
    for j,k in reversed(STEPS):b.insert(j,cue(k))
