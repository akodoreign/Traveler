"""Between the victories. Never touch the six exchange blocks or their conditions."""
from copy import deepcopy
from kudo_staging import code,wait
from smoke_court import route

PREFIX='::Rokugan.lastCourt('
CUES={34:[("dimming",1840),("glade",1750)],35:[("unmask",2370)],36:[("end",0)],
      44:[("cry",1820)],46:[("end",0)]}

def beat(items):
    return [q for k,d in items for q in [code(f'{PREFIX}"{k}");')]+([wait(d)]if d else [])]

def original(room):
    before=deepcopy(room)
    seq=route(before)
    for i,items in CUES.items():
        if not seq[i].get("code","").startswith(PREFIX):continue
        block=beat(items)
        assert seq[i:i+len(block)]==block
        del seq[i:i+len(block)]
    return before

def stage(maps):
    room=maps.get("M453")
    if not room or original(room)!=room:return
    seq=route(room)
    assert seq[32]["gid"]==168 and seq[46]["gid"]==169
    assert seq[33]["lvar"]=="G1193" and seq[33]["rvar"]is True
    assert "stars go out one by one"in seq[34]["text"] and "empty, and glow blue"in seq[35]["text"]
    assert seq[37]["lvar"]=="G1196"and seq[37]["rvar"]is False
    assert "EMPRESS!"in seq[44]["text"] and "obsidian"in seq[45]["text"]
    for i in sorted(CUES,reverse=True):
        seq[i:i]=beat(CUES[i])
