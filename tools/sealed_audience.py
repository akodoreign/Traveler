"""Only the first Kagehisa audience. The pickup and save triple stay outside."""
from copy import deepcopy
from kudo_staging import code


BEATS=((5,"offer"),(6,"chief"),(7,"take"),(8,"accept"),(9,"close"),
       (10,"seal"),(11,"look"),(12,"why"),(13,"end"))


def cue(k):
    return code('::Rokugan.sealedAudience("'+k+'");')


def body(room):
    return room["event"]["#12#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def original(room):
    old=deepcopy(room)
    b=body(old)
    for i,(j,k) in reversed(list(enumerate(BEATS))):
        assert b.pop(i+j)==cue(k)
    return old


def stage(maps):
    if "M514" not in maps:return
    b=body(maps["M514"])
    if b[5]==cue("offer"):return
    assert b[0]["lvar"]=="G542" and b[15]["lvar"]=="G519" and "1053"in b[16]["code"]
    for j,k in reversed(BEATS):b.insert(j,cue(k))
