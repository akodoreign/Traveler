"""The morning after the raid. Keep the garrison office event in charge."""
from copy import deepcopy

from kudo_staging import code,flag,setv


KEYS="report months answer ribs half leave rather stubborn coast rest refuse guard cart good try go".split()
PREFIX="::Rokugan.tomoeReport("


def cue(k):
    return code(f'{PREFIX}"{k}");')


def body(room):
    ev=room["event"]
    assert ev["#2#"]["mdlid"]=="EP327"
    page=ev["#3#"]["page"][1]
    branch,=page["cmdblock"]
    assert page["trigger"]==6
    assert page["reqs"]==branch["reqs"]==[flag("G011",False),flag("G010")]
    rows,=branch["cmdblocks"]
    return rows


def strip(rows):
    return [row for row in rows if not row.get("code","").startswith(PREFIX)]


def original(room,mid):
    out=deepcopy(room)
    if mid=="M110":
        rows=body(out)
        rows[:]=strip(rows)
    return out


def stage(maps):
    if "M110" not in maps:return
    rows=body(maps["M110"])
    base=deepcopy(strip(rows))
    assert base[0]==setv("G011") and len(base) in (18,19)
    assert all(c["cmd"]=="cmd_showmsg" for c in base[1:18])
    assert base[1]["text"].startswith("A cramped garrison office.")
    assert base[17]["text"].startswith("Objective: escort the supply cart")
    if len(base)==19:
        assert (base[18]["lvar"],base[18]["rvar"])==("G1227",8)
    revised=[base[0]]
    for i,k in enumerate(KEYS,1):
        line=base[i]
        if k in ("answer","half","rather","refuse","cart","try"):
            assert line["name"]=="Hiruma Natsuko"
            mood="neutral" if k=="answer" else "determined"
            # Accept both orders of the existing script emote pass.
            assert line["text"].startswith(f"[{mood}] ") or line.get("emo")==mood
        elif k!="report":
            assert line["name"]=="Hida Tomoe"
        revised.extend((cue(k),line))
    revised.extend((cue("end"),*base[17:]))
    if len(base)!=len(rows) and rows!=revised:
        raise ValueError("Partial report M110 #3")
    rows[:]=revised
