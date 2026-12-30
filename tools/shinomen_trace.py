"""Evidence from the empty tent and Hiruto's answer, before the victory notice."""
from copy import deepcopy
from kudo_staging import code

STEPS=((1,"tent"),(2,"grey"),(3,"cut"),(4,"north"),(5,"river"),(6,"niece"),(7,"enough"),(8,"end"))


def body(room):
    return room["event"]["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def cue(k):
    return code('::Rokugan.shinomenTrace("'+k+'");')


def original(room):
    old=deepcopy(room)
    b=body(old)
    for i,(j,k)in reversed(list(enumerate(STEPS))):
        assert b.pop(i+j)==cue(k)
    return old


def stage(maps):
    if "M277"not in maps:return
    b=body(maps["M277"])
    if b[1]==cue("tent"):return
    assert b[0]["lvar"]=="G583" and "Shinomen"in b[3]["text"] and "complete."in b[8]["text"]
    for j,k in reversed(STEPS):b.insert(j,cue(k))
