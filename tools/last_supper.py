"""Meal at the roadside inn after the journeys. Original actors and memories."""
from copy import deepcopy
from kudo_staging import code

MAIN={1:'inn',2:'voices',3:'smile',6:'end'}
CONDITIONS={4:('girl','space','mistake'),5:('note',)}

def cue(key):
    return code('::Rokugan.sharedSupper("'+key+'");')

def story(room):
    return room['event']['#9#']['page'][1]['cmdblock'][0]['cmdblocks'][0]

def stage(maps):
    if 'M455' not in maps:return
    s=story(maps['M455'])
    if s[1]==cue('inn'):return
    assert s[0]['lvar']=='G1204' and len(s)==12
    assert 'a pot of soup' in s[2]['text']
    assert s[3]['text']=='Sayo sits in the middle, and says nothing at all, and smiles.'
    for i,flag in ((4,'G1142'),(5,'G1114')):
        assert s[i]['reqs']==[dict(lvar=flag,op='==',rvar=True)]
        arm=s[i]['cmdblocks'][0]
        keys=CONDITIONS[i]
        assert len(arm)==len(keys)
        if i==4:
            assert arm[1]['text']=='A pause.' and arm[2]['zoom'] and arm[0]['emo']==arm[2]['emo']=='determined'
        else:
            assert 'old Mosuke' in arm[0]['text']
        for n,k in reversed(list(enumerate(keys))):arm.insert(n,cue(k))
    assert 'P105' in s[6]['code'] and s[11]['dest']['mapid']=='M382'
    for n,k in reversed(list(MAIN.items())):s.insert(n,cue(k))

def original(room):
    out=deepcopy(room)
    s=story(out)
    for n,k in MAIN.items():assert s.pop(n)==cue(k)
    for i,keys in CONDITIONS.items():
        arm=s[i]['cmdblocks'][0]
        for n,k in enumerate(keys):assert arm.pop(n)==cue(k)
    return out
