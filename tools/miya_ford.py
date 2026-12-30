"""A meeting at the ford and a road inspection, after either way of paying the chief."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.miyaFord("'+k+'");')


def body(room):
    return room["event"]["#6#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


BEATS=((1,"bank"),(2,"reed"),(3,"reply"),(4,"guest"),(9,"papers"),(10,"question"),
       (12,"pass"),(13,"end"))


def original(room):
    old=deepcopy(room)
    a=body(old)
    for i,(j,k)in reversed(list(enumerate(BEATS))):
        assert a.pop(i+j)==cue(k)
    for tag,branch in zip(("polite","rude"),a[11]['cmdblocks'],strict=True):
        assert branch.pop(0)==cue(tag)
    return old


def stage(maps):
    if 'M267'not in maps:return
    a=body(maps["M267"])
    if a[1]==cue("bank"):return
    assert len(a)==16 and a[0]["lvar"]=="G546"
    assert [a[i]["lvar"]for i in (5,6,7,13,15)]==["G456","G232","G523","G522","G1227"]
    assert a[15]["rvar"]==56 and len(a[11]["cmdblocks"])==2
    for tag,branch in zip(("polite","rude"),a[11]["cmdblocks"],strict=True):
        branch.insert(0,cue(tag))
    for i,k in reversed(BEATS):
        a.insert(i,cue(k))
