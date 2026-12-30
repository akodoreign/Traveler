"""Open the first court battle on its two actual champions and hovering bride."""
from copy import deepcopy
from kudo_staging import code,wait
PREFIX='::Rokugan.smokeCourt('
CUES={4:("lift",2180),5:("vow",1316),6:("swords",2771),8:("end",0)}

def beat(tag,hold=0):
    return [code(f'{PREFIX}"{tag}");')]+([wait(hold)]if hold else [])

def route(room):
    return room["event"]["#3#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]

def original(room):
    before=deepcopy(room)
    rows=route(before)
    for pos,(key,span) in CUES.items():
        if not rows[pos].get("code","").startswith(PREFIX):continue
        steps=beat(key,span)
        assert rows[pos:pos+len(steps)]==steps
        del rows[pos:pos+len(steps)]
    return before

def stage(maps):
    hall=maps.get("M453")
    if not hall or original(hall)!=hall:return
    rows=route(hall)
    assert rows[0]["lvar"]=="G1195"and rows[0]["rvar"]is True
    assert "wings of smoke" in rows[4]["text"] and rows[5]["name"]=="Doji Nashiko"
    assert "Two samurai" in rows[6]["text"]
    assert [row.get("gid")for row in rows if row.get("gid")]==[167,168,169]
    assert [rows[n+1]["lvar"]for n in (8,17,31)]==["G1192","G1193","G1194"]
    for i in sorted(CUES,reverse=True):
        rows[i:i]=beat(*CUES[i])
