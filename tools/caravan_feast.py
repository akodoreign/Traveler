"""The welcome at the valley and Naohida's first meal as heir."""
from copy import deepcopy
from kudo_staging import code

MAIN={1:'crest',2:'valleys',3:'sleeve',4:'laugh',6:'end'}
HEIR=('first','cake')

def cue(key):
    return code('::Rokugan.valleyWelcome("'+key+'");')

def story(room):
    return room['event']['#10#']['page'][1]['cmdblock'][0]['cmdblocks'][0]

def stage(maps):
    if 'M413' not in maps:return
    script=story(maps['M413'])
    if script[1]==cue('crest'):return
    assert script[0]['lvar']=='G1203' and len(script)==12
    assert script[3]['text'].endswith('Persimmon bites him.')
    assert script[4]['text']=='Everyone laughs. Even the daimyo.'
    assert script[5]['reqs']==[dict(lvar='G1030',op='==',rvar=True)]
    feast=script[5]['cmdblocks'][0]
    assert len(feast)==2 and feast[1]['text']=='Tamotsu passes him a rice cake under the table.'
    assert 'P107' in script[6]['code'] and script[-1]['dest']['mapid']=='M455'
    for n in range(1,-1,-1):feast.insert(n,cue(HEIR[n]))
    for n,k in reversed(list(MAIN.items())):script.insert(n,cue(k))

def original(room):
    out=deepcopy(room)
    script=story(out)
    for n,k in MAIN.items():assert script.pop(n)==cue(k)
    feast=script[5]['cmdblocks'][0]
    for n,k in enumerate(HEIR):assert feast.pop(n)==cue(k)
    return out
