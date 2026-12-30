"""Meditation after the original MP restoration at the camp shrine."""
from copy import deepcopy
from kudo_staging import code


def body(room):
    return room["event"]["#10#"]["page"][0]["cmdblock"][1]["cmdblocks"][1]


def cue(k):
    return code('::Rokugan.stonePrayer("'+k+'");')


def original(room):
    result=deepcopy(room)
    b=body(result)
    assert b.pop(3)==cue("end") and b.pop(1)==cue("kneel")
    return result


def stage(maps):
    if "M274" not in maps:return
    b=body(maps["M274"])
    if b[1]==cue("kneel"):return
    assert len(b)==2 and "MP restored" in b[1]["text"] and b[0]["cmd"]=="cmd_hpmp" and b[0]["pid"]=="MP"
    b.insert(1,cue("kneel"))
    b.append(cue("end"))
