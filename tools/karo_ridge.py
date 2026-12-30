"""Shogen's short audience after the ambush on the Ask route."""
from copy import deepcopy
from kudo_staging import code
from ridge_ambush import BEATS as AMBUSH


def body(room):
    return room["event"]["#9#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


START=10+len(AMBUSH)
BEATS=((0,"demand"),(1,"laugh"),(2,"polite"),(3,"end"))


def cue(k):
    return code('::Rokugan.karoRidge("'+k+'");')


def original(room):
    old=deepcopy(room)
    b=body(old)
    for i,(j,k) in reversed(list(enumerate(BEATS))):
        assert b.pop(START+i+j)==cue(k)
    return old


def stage(maps):
    if "M270"not in maps:return
    b=body(maps["M270"])
    if b[START]==cue("demand"):return
    assert b[START-1]['lvar']=='G533' and b[START+3]['lvar']=='G535'
    assert "Over the last ridge" in b[START]['text']
    for j,k in reversed(BEATS):
        b.insert(START+j,cue(k))
