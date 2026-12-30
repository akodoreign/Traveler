"""Only the interval after X167. Keep each camp's unmodified swap and list."""
from copy import deepcopy
from kudo_staging import code,wait
from smoke_court import route

PREFIX='::Rokugan.timeCourt('
CUES={17:("freed",2340),18:("end",0),21:("stars",3280),22:("age",1980),24:("end",0)}

def beat(tag,hold=0):
    return [code(f'{PREFIX}"{tag}");')]+([wait(hold)]if hold else [])

def original(room):
    before=deepcopy(room)
    seq=route(before)
    for pos,pair in CUES.items():
        if not seq[pos].get("code","").startswith(PREFIX):continue
        group=beat(*pair)
        assert seq[pos:pos+len(group)]==group
        del seq[pos:pos+len(group)]
    return before

def stage(maps):
    room=maps.get("M453")
    if not room or original(room)!=room:return
    seq=route(room)
    assert seq[15]["gid"]==167 and seq[24]["gid"]==168 and seq[38]["gid"]==169
    assert seq[16]["lvar"]=="G1192"and seq[16]["rvar"]is True
    assert "sit down in the poppies"in seq[17]["text"]
    assert "fSwapAll()"in seq[18]["cmdblocks"][1][0]["code"]
    assert "Party B steps in"in seq[19]["cmdblocks"][1][0]["text"]
    assert "fFight()"in seq[20]["cmdblocks"][1][0]["text"]
    assert "starfield"in seq[21]["text"]and "Look how you end"in seq[22]["text"]
    for pos in sorted(CUES,reverse=True):
        seq[pos:pos]=beat(*CUES[pos])
