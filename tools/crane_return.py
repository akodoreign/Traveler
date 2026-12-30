"""Keep the four Crane arrivals between Benjiro and the Mirumoto army."""
from copy import deepcopy
from kudo_staging import code,wait
from smoke_court import route

PREFIX='::Rokugan.craneReturn('
# (guard, arm, ordinal in that arm). A preceding insertion moves later ordinals.
CUES=((66,0,0,"litter",2410),(66,1,0,"family",1796),
      (67,0,0,"proud",1211),(67,0,2,"again",963),(67,1,0,"house",1378),
      (68,0,0,"lights",2410),(69,0,0,"merchant",2712))

def beat(tag,ms):
    return [code(f'{PREFIX}"{tag}");')]+([wait(ms)]if ms else [])

def original(room):
    before=deepcopy(room)
    rows=route(before)
    if not rows[66]["cmdblocks"][0][0].get("code","").startswith(PREFIX):return before
    for pos,arm,i,tag,ms in CUES:
        part=rows[pos]["cmdblocks"][arm]
        chunk=beat(tag,ms)
        assert part[i:i+len(chunk)]==chunk
        del part[i:i+len(chunk)]
    assert rows[70:71]==beat("end",0)
    del rows[70]
    return before

def stage(maps):
    room=maps.get("M453")
    if not room or original(room)!=room:return
    rows=route(room)
    assert "Moto Benjiro" in rows[65]["cmdblocks"][0][0]["text"]
    assert "Mirumoto army" in rows[70]["cmdblocks"][0][0]["text"]
    for i,g in enumerate((429,433,311,316)):
        assert rows[i+66]["reqs"]==[{"lvar":"G"+str(g),"op":"==","rvar":True}]
    rows[70:70]=beat("end",0)
    for pos,arm,i,tag,ms in reversed(CUES):
        part=rows[pos]["cmdblocks"][arm]
        assert part[i]["cmd"]=="cmd_showmsg"
        part[i:i]=beat(tag,ms)
