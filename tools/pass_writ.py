"""The three pass sentries and the two papers in the snow."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.passWrit("'+k+'");')


def body(room):
    return room["event"]["#6#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


BEATS=((1,"boots"),(2,"threat"),(3,"reply"),(5,"end"),(7,"snow"),(7,"folio"),
       (10,"letter"),(11,"deny"),(12,"end"))


def original(room):
    old=deepcopy(room)
    a=body(old)
    for i,(j,k)in reversed(list(enumerate(BEATS))):
        assert a.pop(i+j)==cue(k)
    assert a[9]['cmdblocks'][0].pop(0)==cue('compare')
    return old


def stage(maps):
    if 'M270'not in maps:return
    a=body(maps['M270'])
    if a[1]==cue('boots'):return
    assert len(a)==16 and a[0]['lvar']==a[6]['lvar']=='G529' and a[5]['gid']==65
    assert a[14]['lvar']=='G530' and 'I160'in str(a[12]) and 'P102'in a[8]['code']
    a[9]['cmdblocks'][0].insert(0,cue('compare'))
    for j,k in reversed(BEATS):
        a.insert(j,cue(k))
