"""A living trunk bears the inscription. Sayo walks on before the other travelers."""
from copy import deepcopy
from pearl_road import beat,original,route

ROLES=("P100","P101","P102","P103","P104","P105","P106","P107")
CUES=("crab","crane","dragon","lion","phoenix","scorpion","unicorn","walker")

def stage(maps):
    room=maps.get("M448")
    if not room:return
    saved=original(room)
    if room!=saved:return
    rows=route(room,"#3#")
    assert len(rows)==12 and rows[0]["lvar"]=="G1180"
    assert rows[2]["text"].endswith('"Here is your bushido. Honestly."')
    assert "Sayo"==rows[10]["name"]
    result=[rows[0],*beat("bark",1747),rows[1],*beat("words",1299),rows[2]]
    for cue,row in zip(CUES,rows[3:11]):
        result.extend(beat(cue,967 if cue=="walker"else 748))
        result.append(row)
    rows[:]=[*result,*beat("onward",4533),rows[11],*beat("end")]
    assert original(room)==saved
