"""The stolen satchel. Both controlled blocks belong to the same Lost Letters route."""
from copy import deepcopy
from kudo_staging import code

ROUTE={"M216":"patrol","M210":"receipt"}


def cue(k):
    return code('::Rokugan.borrowedPoem("'+k+'");')


def shell(room,mid):
    if mid=="M210":return room["event"]["#96#"]["page"][3]["cmdblock"]
    return room["event"]["#81#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def stage(maps):
    for mid,kind in ROUTE.items():
        if mid not in maps:continue
        a=shell(maps[mid],mid)
        if a[0]==cue(kind):continue
        if kind=="patrol":
            assert a[1]["gid"]==1 and "reading a poem aloud" in a[0]["text"]
        else:
            assert a[1]["lvar"]=="G1258" and a[0]["text"].startswith("Unread?")
        a.insert(1,cue("end"))
        a.insert(0,cue(kind))


def original(room,mid="M216"):
    out=deepcopy(room)
    a=shell(out,mid)
    assert a.pop(0)==cue(ROUTE[mid])
    assert a.pop(1)==cue("end")
    return out
