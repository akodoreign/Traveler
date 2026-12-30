"""Last view of the capital. All names and appearances stay as written."""
from copy import deepcopy
from kudo_staging import code

MAIN={1:'river',3:'watcher',4:'beat',5:'year',6:'rooster',7:'title',9:'end'}

def cue(k):
    return code('::Rokugan.endLanterns("'+k+'");')
def story(room):
    return room['event']['#28#']['page'][1]['cmdblock'][0]['cmdblocks'][0]
def stage(maps):
    if 'M456' not in maps:return
    a=story(maps['M456'])
    if a[1]==cue('river'):return
    assert len(a)==16 and a[0]['lvar']=='G1206'
    assert 'lantern festival' in a[2]['text'] and 'masked figure' in a[3]['text']
    assert a[7]['text']=='THE END' and a[8]['text']=='(Thank you for playing.)'
    assert 'P100' in a[9]['code'] and 'fJoinAll' in a[9]['code']
    assert a[10]['lvar']=='G1207' and a[-1]['dest']['mapid']=='M445'
    for i,k in reversed(list(MAIN.items())):a.insert(i,cue(k))
def original(room):
    out=deepcopy(room)
    a=story(out)
    for i,k in MAIN.items():assert a.pop(i)==cue(k)
    return out
