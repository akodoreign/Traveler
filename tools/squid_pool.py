"""Two guarded moments in the White Squid shrine, before the existing prompts."""
from copy import deepcopy

from kudo_staging import code,flag

PREFIX="::Rokugan.squidPool("
VISITS=((3,1,"G399",("work","drift"),"A sea-cave shrine."),
        (4,0,"G409",("glow",),"At the tide-pool's edge"))


def cue(key):
    return code(PREFIX+'"'+key+'");')


def body(room,n,p,var):
    event=room["event"][f"#{n}#"]["page"][p]
    guard,=event["cmdblock"]
    assert guard["cmd"]=="cmd_if" and guard["reqs"]==[flag(var,False)]
    assert event["trigger"]==(6 if n==3 else 5)
    group,=guard["cmdblocks"]
    return group


def original(room,mid):
    out=deepcopy(room)
    if mid=="M226":
        for n,p,var,_,_ in VISITS:
            group=body(out,n,p,var)
            group[:]=[c for c in group if not c.get("code","").startswith(PREFIX)]
    return out


def stage(maps):
    if "M226" not in maps:return
    for n,p,var,keys,intro in VISITS:
        group=body(maps["M226"],n,p,var)
        raw=[c for c in group if not c.get("code","").startswith(PREFIX)]
        assert raw[0]["lvar"]==var and raw[0]["rvar"] is True
        assert raw[1]["text"].startswith(intro)
        if n==3:
            assert raw[2]["text"]=="The shrine's outer gate." and raw[3]["text1"]=="Not yet."
        out=[raw[0],*(cue(k) for k in keys),raw[1],cue("end"),*raw[2:]]
        if group not in (raw,out):raise ValueError("Partial White Squid staging")
        group[:]=out
