"""Sayo at the west gate of Osano-Wo. Keep the stockade services intact."""
from copy import deepcopy

from kudo_staging import code, flag, wait

CALL="::Rokugan.shrineWelcome("


def gate(events):
    page=events["#2#"]["page"][1]
    item,=page["cmdblock"]
    assert page["reqs"]==item["reqs"]==[flag("G1172",False),flag("G1162")]
    return item["cmdblocks"][0]


def beat(tag,ms=0):
    rows=[code(f'{CALL}"{tag}");')]
    if ms:rows.append(wait(ms))
    return rows


def original(events):
    raw=deepcopy(events)
    rows=gate(raw)
    for name,ms in SHOTS:
        c=beat(name,ms)
        if c[0] in rows:
            i=rows.index(c[0])
            assert rows[i:i+len(c)]==c
            del rows[i:i+len(c)]
    return raw


SHOTS=(("walls",1141),("lift",1688),("wavegirl",1225),("sayo",1147),
       ("jinnai",1013),("abbot",1361),("end",0))


def stage(maps):
    if "M445" not in maps:return
    events=maps["M445"]["event"]
    if gate(events)[1]==beat(*SHOTS[0])[0]:return
    events["#2#"]=deepcopy(events["#2#"])
    rows=gate(events)
    assert rows[0]["lvar"]=="G1172" and rows[7]["lvar"]=="G1079"
    assert rows[8]["lvar"]=="G232" and rows[8]["rvar"]==15 and rows[10]["lvar"]=="G1172"
    assert [r.get("name","")for r in rows[3:7]]==["Jinnai","Sayo","Jinnai","Abbot of Osano-Wo"]
    assert "opens the gate" in rows[2]["text"]
    cues=[]
    for shot,row in zip(SHOTS,rows[1:7]):
        cues+=beat(*shot)+[row]
    rows[1:7]=cues+beat(*SHOTS[-1])
