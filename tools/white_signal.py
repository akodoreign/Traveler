"""The arrow volley and the three distinct signals after the third wave."""
from copy import deepcopy
from kudo_staging import code

CUES=("spears","whistle","fan")
START=((1,"loose"),(1,"rain"),(2,"high"),(3,"end"))


def body(room):
    return room["event"]["#7#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


def cue(k):
    return code('::Rokugan.whiteSignal("'+k+'");')


def original(room):
    old=deepcopy(room)
    b=body(old)
    for i,(j,k)in reversed(list(enumerate(START))):
        assert b.pop(i+j)==cue(k)
    for i,k in enumerate(CUES,4):
        d=b[i]["cmdblocks"][0]
        assert d.pop(2)==cue("end")and d.pop(0)==cue(k)
    return old


def stage(maps):
    if "M276"not in maps:return
    b=body(maps["M276"])
    if b[1]==cue("loose"):return
    assert b[0]["lvar"]=="G564"and b[3]["gid"]==72
    for i,k in enumerate(CUES,4):
        assert b[i]["reqs"]==[dict(lvar="G556",op="==",rvar=i-3)]
        d=b[i]["cmdblocks"][0]
        assert len(d)==1
        d[:]=[cue(k),d[0],cue("end")]
    for j,k in reversed(START):b.insert(j,cue(k))
