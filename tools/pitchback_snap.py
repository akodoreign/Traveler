"""Pitchwood. Do not reanimate a Pitchback already beaten on an older visit."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.pitchbackSnap("'+k+'");')


def stage(maps):
    if 'M495' not in maps:return
    old,fight=maps['M495']['event']['#4#']['page']
    a=fight['cmdblock']
    if a[0]==cue('rise'):return
    assert a[3:]==old['cmdblock'] and 'Two huge jaws' in a[0]['text']
    assert a[1]['mapid']=='M821' and [e['id']for e in a[1]['enemies']]==['E954']
    assert a[2]['lvar']=='G1766'
    a.insert(1,cue('end'))
    a.insert(0,cue('rise'))


def original(room):
    out=deepcopy(room)
    a=out['event']['#4#']['page'][1]['cmdblock']
    assert a.pop(0)==cue('rise') and a.pop(1)==cue('end')
    return out
