"""Sanae's return at the west pier, after the invitation and before the hunt."""
from copy import deepcopy
from crane_camp import CLEAR, access
from kudo_staging import code, flag
from port_dispatch import BRING, RECALL


LINES=("So. You need me after all, Rensei-san.",
       "Very well. I shall be seasick with great dignity.",
       "Lady Sanae comes aboard. (She stands in the third row again.)")
CALLS=tuple(code(f'::Rokugan.portBoarding("{key}");')
            for key in ("fetch","dignity","board","end"))


def change(room,active):
    lady=room["event"]["#3#"]
    assert lady["mdlid"]=="EP305" and lady["reqs0"]==[flag("G402",False)]
    p=lady["page"][1]
    assert p["reqs"]==RECALL and p["trigger"]==2
    c=p["cmdblock"]
    spoken=[m for m in c if m["cmd"]=="cmd_showmsg"]
    assert tuple(m["text"] for m in spoken)==LINES
    assert [m["name"] for m in spoken]==["Doji Sanae","Doji Sanae",""]
    clear,=(m for m in c if m["cmd"]=="cmd_compute")
    assert (clear["lvar"],clear["op"],clear["rvar"])==("G1649","=",False)
    ask,accept,aboard=spoken
    fetch,dignity,board,end=CALLS
    old=[ask,clear,accept,aboard,CLEAR]
    new=[*access(BRING),fetch,ask,clear,dignity,accept,board,aboard,end,CLEAR]
    if c not in (old,new):
        raise ValueError("Review Lady Sanae’s invitation at the west pier")
    c[:]=deepcopy(new if active else old)


def stage(maps):
    if "M220" in maps:change(maps["M220"],True)


def original(room,mid):
    old=deepcopy(room)
    if mid=="M220":change(old,False)
    return old
