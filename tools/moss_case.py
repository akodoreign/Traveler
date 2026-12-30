"""Morishu's lost case at the waterfall. The page owns both grants and the reply."""
from copy import deepcopy
from kudo_staging import code

BEATS={0:'moss',2:'lift',4:'stone',5:'letter',7:'end'}
def cue(k):
    return code('::Rokugan.mossCase("'+k+'");')

def story(room):
    return room['event']['#11#']['page'][1]['cmdblock']

def stage(maps):
    if 'M203' not in maps:return
    a=story(maps['M203'])
    if a[0]==cue('moss'):return
    assert len(a)==9 and 'broken cord' in a[0]['text']
    assert [a[i]['itemid'] for i in (1,3)]==['I142','I133']
    assert 'Mother.' in a[5]['text'] and a[6]['reqs']==[dict(lvar='G1321',op='==',rvar=True)]
    assert a[6]['cmdblocks'][0][0]['name']=='Kakita Rensei' and a[-1]['lvar']=='G337'
    a[6]['cmdblocks'][0].insert(0,cue('unsent'))
    for i,k in reversed(list(BEATS.items())):a.insert(i,cue(k))

def original(room):
    out=deepcopy(room)
    a=story(out)
    for i,k in BEATS.items():assert a.pop(i)==cue(k)
    assert a[6]['cmdblocks'][0].pop(0)==cue('unsent')
    return out
