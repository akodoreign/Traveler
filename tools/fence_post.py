"""A slow fall and a bow for Farmer Isao's boar, after its original battle."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.fencePost("'+k+'");')


def story(room):
    return room['event']['#128#']['page'][0]['cmdblock']


def stage(maps):
    if 'M204' not in maps:return
    a=story(maps['M204'])
    if a[0]==cue('stake'):return
    assert len(a)==3 and 'collar of office' in a[0]['text']
    assert a[1]['gid']==8 and a[2]['reqs']==[dict(lvar='RESULT',op='==',rvar=1)]
    win,=a[2]['cmdblocks']
    assert len(win)==2 and win[0]['reqs']==[dict(lvar='G1321',op='==',rvar=True)]
    assert win[1]['lvar']=='G2536'
    win.insert(1,cue('end'))
    win.insert(0,cue('honour'))
    a.insert(1,cue('end'))
    a.insert(0,cue('stake'))


def original(room):
    out=deepcopy(room)
    a=story(out)
    assert a.pop(0)==cue('stake') and a.pop(1)==cue('end')
    win,=a[2]['cmdblocks']
    assert win.pop(0)==cue('honour') and win.pop(1)==cue('end')
    return out
