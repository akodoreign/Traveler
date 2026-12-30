"""Only the return to the karo, after deciding to ask."""
from copy import deepcopy
from kudo_staging import code


BEATS=((1,"brush"),(2,"read"),(3,"broke"),(4,"loyal"),(5,"danger"),(6,"knows"),(7,"end"))


def cue(k):
    return code('::Rokugan.loyalQuestion("'+k+'");')


def body(room):
    return room["event"]["#13#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def original(room):
    old=deepcopy(room)
    b=body(old)
    for i,(j,k)in reversed(list(enumerate(BEATS))):
        assert b.pop(i+j)==cue(k)
    return old


def stage(maps):
    if "M514" not in maps:return
    b=body(maps["M514"])
    if b[1]==cue("brush"):return
    assert b[0]["lvar"]=="G544" and b[7]["lvar"]=="G528" and b[9]["rvar"]==54
    for j,k in reversed(BEATS):b.insert(j,cue(k))
