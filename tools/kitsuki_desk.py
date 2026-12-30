"""The magistrate's count and his three independent keepsakes."""
from copy import deepcopy
from kudo_staging import code

BASIC={1:'seated',2:'murmur',3:'saying',4:'count',5:'plus',6:'frown',7:'akuro',11:'end'}
TOKENS={8:('G819','saviour','burn','turn'),9:('G949','paper','capital'),10:('G814','orchard')}

def scene(room):
    return room['event']['#12#']['page'][1]['cmdblock'][0]['cmdblocks'][0]

def cue(label):
    return code('::Rokugan.kitsukiDesk("'+label+'");')

def stage(maps):
    if 'M528' not in maps:return
    cmds=scene(maps['M528'])
    if cmds[1]==cue('seated'):return
    assert len(cmds)==17 and cmds[0]["lvar"]=="G1200"
    assert cmds[4]["text"]=="He counts on his fingers, like Haruki."
    assert cmds[5]["text"]=="...Seven. Plus one."
    assert cmds[6]["text"]=="He frowns. Then he smiles."
    assert cmds[7]["text"]=="Akuro never could count."
    assert cmds[7]["zoom"] and "P103" in cmds[11]["code"]
    assert cmds[-1]["dest"]["mapid"]=="M242"
    for i,(flag,*labels)in TOKENS.items():
        assert cmds[i]['reqs']==[dict(lvar=flag,op='==',rvar=True)]
        branch=cmds[i]['cmdblocks'][0]
        assert len(branch)==len(labels) and all(c['cmd']=='cmd_showmsg' for c in branch)
        for j,label in reversed(list(enumerate(labels))):
            branch.insert(j,cue(label))
    for i,label in reversed(list(BASIC.items())):
        cmds.insert(i,cue(label))

def original(room):
    out=deepcopy(room)
    cmds=scene(out)
    for i,label in BASIC.items():
        assert cmds.pop(i)==cue(label)
    for i,(_, *labels)in TOKENS.items():
        branch=cmds[i]['cmdblocks'][0]
        for j,label in enumerate(labels):
            assert branch.pop(j)==cue(label)
    return out
