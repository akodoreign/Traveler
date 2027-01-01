"""Stage the morning discovery before the existing Michio party test."""
from copy import deepcopy

from kudo_staging import code,flag,setv

SHOTS=("ring","veil","kneel","mourning","collar","scrolls","hem","clay","question",
       "messenger","nightfall","brush","inquisitor","thrown","walk","lead","end")


def cue(name):
    return code(f'::Rokugan.shrineDiscovery("{name}");')


def project(room,active):
    page=room["event"]["#7#"]["page"][1]
    branch,=page["cmdblock"]
    if any(flag(k,y) not in block["reqs"] for block in (page,branch)
           for k,y in (("G209",True),("G229",False))):
        raise ValueError("Review the dawn trigger")
    commands=branch["cmdblocks"][0]
    rows=[cue(name) for name in SHOTS]
    plain=[c for c in commands if c not in rows]
    if (len(plain)!=24 or plain[0]!=setv("G229") or plain[21]!=setv("G210")
        or not all(c["cmd"]=="cmd_showmsg" for c in plain[1:17])
        or '::Rokugan.partyCount() == 4' not in plain[17]["code"]
        or plain[18]["cmdblocks"][0][1]["playerid"]!="P132"
        or '::Rokugan.partyCount() < ::Rokugan.partyCap()' not in plain[19]["code"]
        or 'playermap["P124"]' not in plain[19]["code"]
        or plain[20]["cmdblocks"][0][0]["playerid"]!="P124"
        or plain[23]["dest"]["mapid"]!="M504"):
        raise ValueError("Review the discovery, company and court transfer")
    adjusted=plain.copy()
    for index,row in reversed(list(enumerate(rows,1))):
        adjusted.insert(index,row)
    if commands not in (plain,adjusted):
        raise ValueError("Partial discovery")
    commands[:]=adjusted if active else plain


def stage(maps):
    if "M147" in maps:project(maps["M147"],True)


def original(room,mid):
    raw=deepcopy(room)
    if mid=="M147":project(raw,False)
    return raw
