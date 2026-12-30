"""Show the same crossing for the harbour master's two greetings."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.tideChart("'+k+'");')


def pages(room):
    return room['event']['#16#']['page']


def stage(maps):
    if 'M210' not in maps:return
    p=pages(maps['M210'])
    if p[0]['cmdblock'][0]==cue('offer'):return
    for i in (0,2):
        a=p[i]['cmdblock']
        assert len(a)==5 and a[0]['name']=='Harbour master'
        assert a[1]['itemid']=='I143' and a[2]['text']=='Got a Tide Chart.'
        assert a[-1]['lvar']=='G363'
        a.insert(3,cue('end'))
        # The accept call waits for both palms to arrive before granting the item.
        a.insert(1,cue('accept'))
        a.insert(0,cue('offer'))
    repeat=p[1]['cmdblock']
    assert len(repeat)==2 and 'Hare' in repeat[1]['text'] and 'Rooster' in repeat[1]['text']
    repeat.insert(2,cue('end'))
    repeat.insert(1,cue('hours'))
    repeat.insert(0,cue('remember'))


def original(room):
    out=deepcopy(room)
    p=pages(out)
    for i in (0,2):
        a=p[i]['cmdblock']
        assert a.pop(0)==cue('offer')
        assert a.pop(1)==cue('accept')
        assert a.pop(3)==cue('end')
    a=p[1]['cmdblock']
    assert a.pop(0)==cue('remember')
    assert a.pop(1)==cue('hours')
    assert a.pop(2)==cue('end')
    return out
