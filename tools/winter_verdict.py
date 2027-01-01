"""The second Winter Court audience. No changes to testimony or departures."""
from copy import deepcopy

from kudo_staging import code,flag,setv

MID="M504"
OPEN=("read","bow","window","strings","know","why","truth","look","tears")
PREFIX="::Rokugan.winterVerdict("
GUESTS=("P123","P120","P124")


def cue(name):
    return code(f'{PREFIX}"{name}");')


def body(room):
    page=room["event"]["#23#"]["page"][1]
    cond,=page["cmdblock"]
    assert page["trigger"]==6 and page["reqs"]==cond["reqs"]==[flag("G216",False),flag("G214")]
    seq,=cond["cmdblocks"]
    return seq


def strip(seq):
    return [row for row in seq if not row.get("code","").startswith(PREFIX)]


def original(room,mid):
    out=deepcopy(room)
    if mid==MID:
        rows=body(out)
        rows[:]=strip(rows)
    return out


def stage(maps):
    if MID not in maps:return
    seq=body(maps[MID])
    base=strip(seq)
    assert base[0]==setv("G216")
    assert all(row["cmd"]=="cmd_showmsg" for row in base[1:13])
    assert "confession" in base[1]["text"] and "plain robes" in base[2]["text"]
    assert [row["name"] for row in base[4:9]]==["Hiruma Natsuko","Kaiu Takakana",
        "Hiruma Natsuko","Kaiu Takakana","Kaiu Takakana"]
    assert "blue in the lantern light" in base[9]["text"]
    assert "complete" in base[10]["text"] and "Objective:" in base[12]["text"]
    # The compass pass and the ladder hint can land before or after us.
    leave=13
    if base[13].get("lvar")=="G1227":
        assert base[13]["rvar"]==14
        leave+=1
    assert base[leave]["text"].startswith("Goro goes back")
    assert base[leave+1:leave+4]==[dict(cmd="cmd_memberop",op=0,playerid=i,slot=None) for i in GUESTS]
    assert base[leave+4]==setv("G216")
    assert len(base)==leave+5 or (len(base)==leave+6 and base[-1].get("desc")=="RT ladder hint")
    plan=dict(enumerate(OPEN,1))
    plan.update({10:"end",leave:"depart",leave+1:"end"})
    revised=[]
    for i,row in enumerate(base):
        if i in plan:revised.append(cue(plan[i]))
        revised.append(row)
    if base!=seq and revised!=seq:raise ValueError("partial Winter Court verdict")
    seq[:]=revised
