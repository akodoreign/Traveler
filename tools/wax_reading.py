"""The original night arrival checks both gates before the forged letter appears."""
from copy import deepcopy
from kudo_staging import code

BEATS=((1,"opened"),(2,"wife"),(3,"pass"),(3,"wax"),(3,"answer"),(4,"end"))


def cue(k):
    return code('::Rokugan.waxReading("'+k+'");')


def body(room):
    return room["event"]["#13#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def original(room):
    result=deepcopy(room)
    b=body(result)
    for i,(j,k)in reversed(list(enumerate(BEATS))):
        assert b.pop(i+j)==cue(k)
    return result


def stage(maps):
    if "M274" not in maps:return
    b=body(maps["M274"])
    if b[1]==cue("opened"):return
    assert b[0]["lvar"]=="G581" and b[4]["lvar"]=="G551"
    assert "fishwife" in b[2]["text"] and "lifted" in b[3]["text"]
    for j,k in reversed(BEATS):b.insert(j,cue(k))
