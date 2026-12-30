"""The lone walk on the Togashi road. Leave the prior escorts alone."""
from copy import deepcopy
from kudo_staging import code

MAIN={1:'evening',2:'walk',3:'favor',6:'east',7:'end'}
BRANCH={4:('G947',['line','hush','answer']),5:('G859',['charm'])}

def cue(k):
    return code('::Rokugan.mitsueReturn("'+k+'");')
def story(room):
    return room['event']['#15#']['page'][1]['cmdblock'][0]['cmdblocks'][0]
def stage(maps):
    if 'M382' not in maps:return
    a=story(maps['M382'])
    if a[1]==cue('evening'):return
    assert len(a)==13 and a[0]['lvar']=='G1205'
    assert 'walks alone' in a[2]['text'] and 'Favor' in a[3]['text']
    assert a[6]['text']=='She keeps walking.' and 'P105' in a[7]['code'] and a[-1]['dest']['mapid']=='M456'
    for n,(flag,cues)in BRANCH.items():
        assert a[n]['reqs']==[dict(lvar=flag,op='==',rvar=True)]
        p=a[n]['cmdblocks'][0]
        assert len(p)==len(cues)
        for i,k in reversed(list(enumerate(cues))):p.insert(i,cue(k))
    for i,k in reversed(list(MAIN.items())):a.insert(i,cue(k))
def original(room):
    out=deepcopy(room)
    a=story(out)
    for i,k in MAIN.items():assert a.pop(i)==cue(k)
    for n,(_,cues)in BRANCH.items():
        p=a[n]['cmdblocks'][0]
        for i,k in enumerate(cues):assert p.pop(i)==cue(k)
    return out
