"""Hana catches up at the old post only after the original wolf victory."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.hanaPost("'+k+'");')


def story(room):
    return room['event']['#87#']['page'][0]['cmdblock']


def stage(maps):
    if 'M203' not in maps:return
    a=story(maps['M203'])
    if a[0]==cue('eyes'):return
    assert len(a)==3 and 'Yellow eyes' in a[0]['text']
    assert a[1]['gid']==6 and a[2]['reqs']==[dict(lvar='RESULT',op='==',rvar=1)]
    win,=a[2]['cmdblocks']
    assert len(win)==2 and win[0]['reqs']==[dict(lvar='G1321',op='==',rvar=True)]
    assert win[1]['lvar']=='G2530'
    win.insert(1,cue('end'))
    win.insert(0,cue('wick'))
    a.insert(1,cue('end'))
    a.insert(0,cue('eyes'))


def original(room):
    out=deepcopy(room)
    a=story(out)
    assert a.pop(0)==cue('eyes') and a.pop(1)==cue('end')
    win,=a[2]['cmdblocks']
    assert win.pop(0)==cue('wick') and win.pop(1)==cue('end')
    return out
