"""A tell in the first commission. The closed fan pins the next offer flat."""
from copy import deepcopy
from kudo_staging import code

CUES={1:("flutter","poems"),5:("map","credit")}


def cue(k):
    return code('::Rokugan.letterFan("'+k+'");')


def pages(room):
    return room["event"]["#96#"]["page"]


def stage(maps):
    if 'M210' not in maps:return
    p=pages(maps['M210'])
    if p[1]['cmdblock'][1]==cue('flutter'):return
    assert 'moving far too fast' in p[1]['cmdblock'][1]['text']
    assert 'under a closed fan' in p[5]['cmdblock'][1]['text']
    for i,(first,second) in CUES.items():
        a=p[i]['cmdblock']
        assert a[3]['cmd']=='cmd_choices' and not a[3]['cmdblocks'][1]
        assert a[3]['cmdblocks'][0][0]['lvar']==('G1256' if i==1 else 'G1259')
        if i==1:
            for arm in a[3]['cmdblocks']:
                arm[:0]=[cue('lower'),cue('end')]
        a.insert(3,cue('ask' if i==1 else 'end'))
        a.insert(2,cue(second))
        a.insert(1,cue(first))


def original(room):
    out=deepcopy(room)
    p=pages(out)
    for i,(first,second) in CUES.items():
        a=p[i]['cmdblock']
        assert a.pop(1)==cue(first)
        assert a.pop(2)==cue(second)
        assert a.pop(3)==cue('ask' if i==1 else 'end')
        if i==1:
            for arm in a[3]['cmdblocks']:
                assert arm[:2]==[cue('lower'),cue('end')]
                del arm[:2]
    return out
