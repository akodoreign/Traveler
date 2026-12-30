"""Only the X067 ambush and mercy decision are shared."""
from copy import deepcopy
from kudo_staging import code
from hermit_pine import BEATS as HERMIT


def cue(k):
    return code('::Rokugan.ridgeAmbush("'+k+'");')


SITES={"M271":("#3#",24+len(HERMIT)),"M270":("#9#",1)}
BEATS=((0,"rocks"),(1,"orders"),(2,"defy"),(3,"blade"),(4,"end"),(5,"hurt"),(6,"knows"),(8,"end"))


def body(room,mid):
    i,_=SITES[mid]
    return room['event'][i]['page'][0]['cmdblock'][0]['cmdblocks'][0]


def original(room,mid="M270"):
    old=deepcopy(room)
    a=body(old,mid)
    offset=SITES[mid][1]
    for i,(j,k)in reversed(list(enumerate(BEATS))):
        assert a.pop(offset+i+j)==cue(k)
    yes,no=a[offset+7]['cmdblocks']
    assert yes.pop(1)==cue('spare')
    assert no.pop(0)==cue('letters')
    return old


def stage(maps):
    same=None
    for mid,(_,offset)in SITES.items():
        if mid not in maps:continue
        a=body(maps[mid],mid)
        if a[offset]==cue("rocks"):continue
        old=a[offset:offset+9]
        assert same is None or old==same
        same=deepcopy(old)
        assert old[4]['gid']==67 and old[8]['lvar']=='G533'
        yes,no=old[7]['cmdblocks']
        assert yes[0]['lvar']=='G534'and len(no)==1
        yes.insert(1,cue('spare'))
        no.insert(0,cue('letters'))
        for j,k in reversed(BEATS):a.insert(offset+j,cue(k))
