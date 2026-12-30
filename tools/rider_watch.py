"""Rokuro is already on patrol. The warning remains a one-time arrival."""
from copy import deepcopy
from kudo_staging import code

BEATS=((1,"walk"),(2,"charge"),(3,"answer"),(4,"end"))


def cue(k):
    return code('::Rokugan.riderWatch("'+k+'");')


def body(room):
    return room["event"]["#14#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def original(room):
    result=deepcopy(room)
    b=body(result)
    for i,(j,k)in reversed(list(enumerate(BEATS))):
        assert b.pop(i+j)==cue(k)
    return result


def stage(maps):
    if "M274" not in maps:return
    b=body(maps["M274"])
    if b[1]==cue("walk"):return
    assert b[0]["lvar"]=="G579" and b[5]["lvar"]=="G1227"
    assert "eyes glassy"in b[1]["text"]and "charge at dawn"in b[2]["text"]
    for j,k in reversed(BEATS):b.insert(j,cue(k))
