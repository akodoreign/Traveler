"""The old host at the forest edge, and the offerings before the shrine menu."""
from copy import deepcopy

from kudo_staging import code,flag
from roads_together import beat,block

PREFIX="::Rokugan.forestMarch("


def cue(k):
    return code(PREFIX+'"'+k+'");')


def path(room,mid):
    if mid=="M446":
        return room["event"]["#7#"]["page"][0]["cmdblock"]
    rows=block(room["event"],mid)
    assert rows[1]["reqs"]==[flag("G1801")]
    return rows[1]["cmdblocks"][1]


def original(room,mid):
    out=deepcopy(room)
    if mid in ("M444","M446"):
        seq=path(out,mid)
        seq[:]=[c for c in seq if not c.get("code","").startswith(PREFIX)]
    return out


def stage(maps):
    for mid in ("M444","M446"):
        if mid not in maps:continue
        seq=path(maps[mid],mid)
        raw=[c for c in seq if not c.get("code","").startswith(PREFIX)]
        if mid=="M444":
            assert raw[0]==beat("sky")[0] and raw[4]==beat("meet")[0]
            assert raw[3]["text"].startswith("A Shadowlands host marches out of the great forest")
            dest=[*raw[:3],cue("host"),raw[3],cue("back"),*raw[4:]]
        else:
            assert "a rice ball, and a jade bead" in raw[0]["text"]
            assert raw[1]["text0"]=="Rest and save."
            dest=[cue("rice"),raw[0],cue("end"),*raw[1:]]
        if seq not in (raw,dest):
            raise ValueError("Partial forest edge staging on "+mid)
        seq[:]=dest
