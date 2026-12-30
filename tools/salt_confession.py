"""The report is a recollection. The bridge decision stays with Turning Tide."""
from copy import deepcopy
from kudo_staging import code

CUES=("witness","read","castle","incomplete","end")


def cue(k):
    return code('::Rokugan.saltConfession("'+k+'");')


def branch(room):
    return room["event"]["#18#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def original(room):
    old=deepcopy(room)
    a=branch(old)
    for i,k in enumerate(CUES):
        assert a.pop(i)==cue(k)
    return old


def stage(maps):
    if "M210" not in maps:return
    b=branch(maps["M210"])
    if b[0]==cue("witness"):return
    assert b[0]["text"].startswith("Confessions.")
    assert [c["name"] for c in b[:4]]==["","Doji Sanae","Kakita Rensei","Doji Sanae"]
    assert b[4]["lvar"]=="G384" and b[4]["rvar"] is True
    for i in reversed(range(5)):
        b.insert(i,cue(CUES[i]))
