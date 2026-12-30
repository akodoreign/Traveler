"""The hundred paper umbrellas on the Kakita road. Both encounters use their original gates."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.paperRain("'+k+'");')


def story(room):
    return room['event']['#85#']['page'][0]['cmdblock']


def stage(maps):
    if 'M201' not in maps:return
    a=story(maps['M201'])
    if a[0]==cue('garden'):return
    assert len(a)==3 and 'All of them' in a[0]['text']
    assert (a[1]['mapid'],a[1]['gid'])==('M203',7)
    assert a[2]['reqs']==[dict(lvar='RESULT',op='==',rvar=1)]
    win,=a[2]['cmdblocks']
    assert len(win)==2 and win[1]['lvar']=='G2533'
    assert win[0]['reqs']==[dict(lvar='G1321',op='==',rvar=True)]
    win.insert(1,cue('end'))
    win.insert(0,cue('blue'))
    a.insert(1,cue('end'))
    a.insert(0,cue('garden'))


def original(room):
    out=deepcopy(room)
    a=story(out)
    assert a.pop(0)==cue('garden') and a.pop(1)==cue('end')
    win,=a[2]['cmdblocks']
    assert win.pop(0)==cue('blue') and win.pop(1)==cue('end')
    return out
