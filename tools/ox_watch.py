"""Ukita names the hour of the Ox. Only the accepted courtyard wait advances time."""
from copy import deepcopy
from kudo_staging import code

STILL="Night. The courtyard is very still."
WAIT=code('if(::Rokugan.clock.name()!="Ox")::Rokugan.waitForSceneHour(2.);')


def night(room):
    p=room["event"]["#14#"]["page"][1]["cmdblock"]
    assert p[0]["name"]=="Akodo Ukita" and "hour of the ox" in p[0]["text"]
    menu=p[1]
    assert menu["text0"]=="Wait for night." and menu["text1"]=="Not now."
    assert not menu["cmdblocks"][1]
    return menu["cmdblocks"][0]


def original(room,mid):
    source=deepcopy(room)
    if mid!="M242":return source
    c=night(source)
    assert c[4].get("lvar")=="G458" and c[4].get("rvar") is True
    if c[5]==WAIT:
        assert c[6].pop("rtKeepClock") is True
        del c[5]
    assert c[5]["text"]==STILL and "rtKeepClock" not in c[5] and c[6]["cmd"]=="cmd_screenfxoff"
    return source


def stage(maps):
    if "M242" not in maps:return
    before=original(maps["M242"],"M242")
    c=night(before)
    # The normal Night cue otherwise sets 22:00, even when already in Ox.
    c[5]["rtKeepClock"]=True
    c.insert(5,deepcopy(WAIT))
    night(maps["M242"])[:]=c
