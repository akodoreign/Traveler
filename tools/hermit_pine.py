"""A wood cut, first blood and tea on the direct route only."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.hermitPine("'+k+'");')


def body(room):
    return room["event"]["#3#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


BEATS=((1,"cut"),(2,"seal"),(3,"study"),(4,"laugh"),(7,"steel"),(9,"end"),
       (13,"why"),(16,"bow"),(20,"pour"),(21,"warm"),(21,"end"))


def original(room):
    old=deepcopy(room)
    a=body(old)
    for i,(j,k)in reversed(list(enumerate(BEATS))):
        assert a.pop(i+j)==cue(k)
    return old


def stage(maps):
    if 'M271'not in maps:return
    a=body(maps['M271'])
    if a[1]==cue("cut"):return
    assert len(a)==35 and a[0]['lvar']=='G531' and a[11]['gid']==66 and a[28]['gid']==67
    assert 'P132'in a[9]['code'] and a[18]['lvar']=='G532'
    for j,k in reversed(BEATS):a.insert(j,cue(k))
