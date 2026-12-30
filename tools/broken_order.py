"""The lacquer case opens only after the waystation's original overnight fade."""
from copy import deepcopy
from kudo_staging import code


def cue(key):
    return code('::Rokugan.brokenOrder("'+key+'");')


def body(room):
    return room['event']['#4#']['page'][0]['cmdblock'][1]['cmdblocks'][0]


STEPS=((7,'seal'),(8,'cracked'),(9,'read'),(10,'order'),(21,'path'),(21,'shrine'),(22,'hilt'),(24,'end'))
PARTY=((12,'P102'),(14,'P105'),(16,'P101'),(18,'P100'),(20,'P107'))


def original(room):
    old=deepcopy(room)
    a=body(old)
    for j,(i,key) in reversed(list(enumerate(STEPS))):
        assert a.pop(i+j)==cue(key)
    for i,p in PARTY:
        assert a[i]['cmdblocks'][0].pop(0)==cue(p)
    for b in a[23]['cmdblocks']:
        assert b.pop(1)==cue('answer')
    return old


def stage(maps):
    if 'M268'not in maps:return
    a=body(maps['M268'])
    if a[7]==cue('seal'):return
    assert len(a)==30 and a[2]['color']==255 and a[24]['lvar']=='G525' and '2268'in a[25]['code']
    assert a[29]['cmd']=='cmd_screenfxoff'
    for i,p in PARTY:
        assert p in a[i-1]['code']
        a[i]['cmdblocks'][0].insert(0,cue(p))
    for b in a[23]['cmdblocks']:
        assert b[0]['lvar']=='G527'
        b.insert(1,cue('answer'))
    for i,key in reversed(STEPS):
        a.insert(i,cue(key))
