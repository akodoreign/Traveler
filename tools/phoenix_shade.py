"""Haruki returns Against the Bloodspeakers and writes down Mieko’s advice."""
from copy import deepcopy
from kudo_staging import code

MAIN={1:'garden',2:'volume',3:'flowers',4:'white',5:'write',6:'shade',8:'end'}
REPLY=('quiet','yet','still')

def cue(key):
    return code('::Rokugan.phoenixShade("'+key+'");')

def story(room):
    return room['event']['#6#']['page'][1]['cmdblock'][0]['cmdblocks'][0]

def stage(maps):
    if 'M281' not in maps:return
    script=story(maps['M281'])
    if script[1]==cue('garden'):return
    assert script[0]['lvar']=='G1202' and len(script)==14
    assert script[4]['text']=='The white ones need more shade.'
    assert script[5]['text']=='Haruki writes it down, carefully.'
    assert script[7]['reqs']==[dict(lvar='G697',op='==',rvar=1)]
    reply=script[7]['cmdblocks'][0]
    assert len(reply)==3 and reply[0]['text']=="Mieko doesn't look up."
    assert 'P106' in script[8]['code'] and script[-1]['dest']['mapid']=='M413'
    for n in range(2,-1,-1):reply.insert(n,cue(REPLY[n]))
    for n,k in reversed(list(MAIN.items())):script.insert(n,cue(k))

def original(room):
    out=deepcopy(room)
    script=story(out)
    for n,k in MAIN.items():assert script.pop(n)==cue(k)
    reply=script[7]['cmdblocks'][0]
    for n,k in enumerate(REPLY):assert reply.pop(n)==cue(k)
    return out
