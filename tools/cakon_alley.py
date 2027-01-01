"""Tetsuo's contract starts with Mibu's payment. Preserve clears from earlier saves."""
from copy import deepcopy

from kudo_staging import flag

PAID=flag("G1041")
WAIT=flag("G1043",False)
BEFORE="The river gate is shut. A crowd has gathered in the market to the west."


def alter(room,undo):
    events=room["event"]
    door=events["#3#"]
    gate=door["page"][0]["cmdblock"]
    # The lowered portcullis blocks x111, z17–20. Put the warning and
    # its original step back on the approach side of the bars.
    if (door["pos"] not in ([120,4,19,2],[110,4,19,2]) or
            door["page"][0]["trigger"]!=5 or gate[1].get("pos")!=[-2,0] or
            events["#113#"].get("reqs0")!=[flag("G1043")]):
        raise ValueError("Review the Cakon portcullis")
    door["pos"]=[120 if undo else 110,4,19,2]
    if gate[0]["cmd"]=="cmd_if":
        named,west=gate[0]["cmdblocks"]
        assert gate[0]["reqs"]==[PAID] and west[0]["text"]==BEFORE
        gate[0],=named
    if not gate[0]["text"].startswith("The river gate. Somebody in the alley"):
        raise ValueError("M417 river gate changed")
    if not undo:
        west=dict(gate[0],text=BEFORE)
        gate[0]=dict(cmd="cmd_if",reqs=[PAID],cmdblocks=[[gate[0]],[west]])
    for key in ("#4#","#5#"):
        actor=events[key]
        assert actor["reqs0"] in ([WAIT],[WAIT,PAID])
        actor["reqs0"]=[WAIT] if undo else [WAIT,PAID]
    ambush=events["#6#"]["page"][0]
    trigger,=ambush["cmdblock"]
    assert trigger["reqs"] in ([WAIT],[WAIT,PAID])
    assert ambush["reqs"] in (None,[PAID])
    # Page eligibility does not replace the trigger and marker's own requirements.
    ambush["reqs"]=None if undo else [PAID]
    trigger["reqs"]=[WAIT] if undo else [WAIT,PAID]


def close_commission(room,undo):
    # Some saves already have Tetsuo's tally before Mibu has paid.
    # Honour the contract once without replacing a later objective.
    event=room["event"]["#3#"]["page"][0]
    order,=event["cmdblock"]
    rows,=order["cmdblocks"]
    if rows[-1]["cmd"]=="cmd_if":
        existing=rows.pop()
        if existing["reqs"]!=[WAIT] or len(existing["cmdblocks"])!=1:
            raise ValueError("Review Mibu's commission objective")
        rows.extend(existing["cmdblocks"][0])
    count=1
    if rows[-1]["cmd"]=="cmd_compute":
        x=rows[-1]
        if (x["lvar"],x["op"],x["rvar"])!=("G1227","=",148):
            raise ValueError("Review Mibu's commission HUD")
        count=2
    message=rows[-count]
    if message["cmd"]!="cmd_showmsg" or "The river gate is east, through the alleys." not in message["text"]:
        raise ValueError("Review Mibu's commission objective")
    if not undo:
        rows[-count:]=[dict(cmd="cmd_if",reqs=[WAIT],cmdblocks=[rows[-count:]])]


def stage(maps):
    if "M416" in maps:close_commission(maps["M416"],False)
    if "M417" in maps:alter(maps["M417"],False)


def original(room,mid):
    out=deepcopy(room)
    if mid=="M416":close_commission(out,True)
    if mid=="M417":alter(out,True)
    return out
