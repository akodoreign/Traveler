"""Stage Isao's hands and his neighbours only for the completed boar job."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.harvestBow("'+k+'");')


def page(room):
    return room['event']['#158#']['page'][3]


def stage(maps):
    if 'M202' not in maps:return
    p=page(maps['M202'])
    a=p['cmdblock']
    if a[0]==cue('gift'):return
    assert p['reqs']==[dict(lvar='G2536',op='==',rvar=True),dict(lvar='G2537',op='==',rvar=False)]
    assert len(a)==10 and 'He left four' in a[0]['text'] and 'hamlet bows' in a[8]['text']
    assert a[1]['lvar']=='G2537' and 'searchpush' in a[9]['code']
    for at,key in ((9,'end'),(8,'town'),(1,'end'),(0,'gift')):a.insert(at,cue(key))


def original(room):
    out=deepcopy(room)
    a=page(out)['cmdblock']
    for at,key in ((0,'gift'),(1,'end'),(8,'town'),(9,'end')):assert a.pop(at)==cue(key)
    return out
