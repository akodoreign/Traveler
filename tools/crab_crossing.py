"""The low bridge remains a single visit with two separately guarded battles."""
from copy import deepcopy
from kudo_staging import code

ROUTE=("M216","M210")


def cue(k):
    return code('::Rokugan.crabCrossing("'+k+'");')


def shell(room,mid):
    if mid=="M210":return room["event"]["#96#"]["page"][7]["cmdblock"]
    return room["event"]["#82#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def stage(maps):
    for mid in ROUTE:
        if mid not in maps:continue
        a=shell(maps[mid],mid)
        if mid=="M210":
            if a[0]==cue("credit"):continue
            assert a[0]["text"].startswith("Remembered,")and a[1]["lvar"]=="G1261"
            a.insert(1,cue('end'))
            a.insert(0,cue('credit'))
            continue
        if a[0]==cue("low"):continue
        assert a[1]["gid"]==2 and "two broods" in a[0]["text"]
        assert a[2]["reqs"]==[dict(lvar="RESULT",op="==",rvar=1)]
        b,=a[2]["cmdblocks"]
        assert b[0]==a[1] and b[1]["reqs"]==a[2]["reqs"]
        b[:0]=[cue("next"),cue("end")]
        a.insert(1,cue('end'))
        a.insert(0,cue('low'))


def original(room,mid="M216"):
    out=deepcopy(room)
    a=shell(out,mid)
    assert a.pop(0)==cue("credit"if mid=="M210"else "low")
    assert a.pop(1)==cue("end")
    if mid=="M216":
        b,=a[2]["cmdblocks"]
        assert b.pop(0)==cue("next") and b.pop(0)==cue("end")
    return out
