"""Keep Watchful Falcon on the successful active-captain arm only."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.watchInk("'+k+'");')


def answers(room):
    return [a[0]['cmdblocks'][0] for a in room['event']['#4#']['page'][0]['cmdblock'][1]['cmdblocks']]


def original(room):
    before=deepcopy(room)
    a,_=answers(before)
    for i,k in ((6,'end'),(4,'look'),(2,'blade'),(0,'trace')):
        assert a.pop(i)==cue(k)
    return before


def stage(maps):
    if 'M233'not in maps:return
    a,v=answers(maps['M233'])
    if a[0]==cue('trace'):return
    assert a[1]['text']==v[0]['text'] and 'Scene 2 - The Blade'in a[1]['text']
    assert a[2]['reqs']==[dict(lvar='G1321',op='==',rvar=True)]
    assert a[3:]==v[1:] and a[4]['lvar']=='G423'and a[5]['lvar']=='G421'
    for i,k in ((3,'end'),(2,'look'),(1,'blade'),(0,'trace')):
        a.insert(i,cue(k))
