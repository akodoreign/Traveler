"""The Lion toll is cleared by a writ or by passing the sergeant.

Keep the original repeat available after a deferral, including earlier saves.
The moved village portal can be approached away from the old road centre.
"""
from copy import deepcopy

WON=("G1095","G1096")
LATER=("G1097","G1113","G1138","G1154","G1241","G1363","G1801")
GOAL="Objective: the Village of the Wounded Lion, north, at the foot of the mountain."


def off(*names):
    return [dict(lvar=n,op="==",rvar=False) for n in names]


def repair_objective():
    """Only a denial from the old toll can have left this premature goal."""
    return dict(cmd="cmd_if",reqs=[dict(lvar="G1227",op="==",rvar=158)],
                cmdblocks=[[dict(cmd="cmd_compute",lvar="G1227",op="=",rvar=207)]])


def guard_toll(rows):
    branch,=[c for c in rows if c.get("reqs")==[dict(lvar="G1065",op="==",rvar=True)]]
    pay,walk,later=branch["cmdblocks"][1][-1]["cmdblocks"]
    assert pay[0]["reqs"]==[dict(lvar="MONEY",op=">=",rvar=300)]
    assert walk[-1]["lvar"]=="G1096" and later[0]["cmd"]=="cmd_move"
    short=pay[0]["cmdblocks"][1]
    if short[-1]!=later[0]:
        assert short[-1]["text"]=="Then go round. Or go home."
        short.extend(deepcopy(later))
    # Keep one copy of the same recorded line, together with the optional
    # objective_pass assignment. Fresh maps acquire that write later.
    at=rows.index(branch)+1
    waiting=repair_objective()
    remaining=rows[at:]
    if remaining[0].get("reqs")==off(*WON):
        assert len(remaining)==1 and remaining[0]["cmdblocks"][0]==[waiting]
        remaining=remaining[0]["cmdblocks"][1]
    assert remaining[0]["text"]==GOAL and (len(remaining)==1 or (
        len(remaining)==2 and remaining[1]["lvar"]=="G1227" and remaining[1]["rvar"]==158))
    rows[at:]=[dict(cmd="cmd_if",reqs=off(*WON),cmdblocks=[[waiting],remaining])]


def stage(maps):
    if "M429" not in maps:return
    events=maps["M429"]["event"]
    # M424 #23 opens the north road only after the chapter-two farewell.
    # The far end is also reachable from the village by other travellers.
    intro=events["#4#"]["page"][1]
    begin=off("G1094")+[dict(lvar="G1078",op="==",rvar=True)]+off(*LATER)
    for node in (intro,intro["cmdblock"][0]):
        assert node["reqs"] in (off("G1094"),begin)
        node["reqs"]=deepcopy(begin)
    first=events["#8#"]["page"][0]["cmdblock"][0]
    assert first["cmdblocks"][0][0]["lvar"]=="G1131"
    guard_toll(first["cmdblocks"][0])
    guard_toll(events["#9#"]["page"][0]["cmdblock"])
    # The story may already be beyond this road in old saves. Don't charge
    # or prompt returning travellers, even if the old checkpoint was missed.
    started=dict(lvar="G1094",op="==",rvar=True)
    for key in ("#5#","#6#","#7#","#8#","#9#"):
        entry=events[key]
        req=entry.get("reqs0") or []
        if key!="#8#":assert all(r in req for r in off(*WON))
        entry["reqs0"]=req+[r for r in off(*LATER)+[started.copy()]+off(*WON) if r not in req]
    gate=events["#2#"]["page"]
    assert gate[0]["cmdblock"][0]["text"]=="The Lion checkpoint first."
    gate[0]["reqs"]=[started.copy()]+off(*LATER)
    reject=gate[0]["cmdblock"]
    if reject[-1]!=repair_objective():
        assert len(reject)==2 and reject[-1]["cmd"]=="cmd_move"
        reject.append(repair_objective())
    # Keep role, model, landing, remap and wipe untouched. The original
    # portal's variable bindings still supply all three move parameters.
    portal=events["#85#"]
    assert portal["role"]=="portal" and not portal["back"] and portal["dest"]==dict(mapid="M430",evid=1)
    move=dict(cmd="cmd_mapmove",dest=None,_var=dict(dest="W",wipe="X",remap="Y"))
    # A visitor can also get here from M430 #139 without starting Sayo's chapter.
    active=[started.copy()]+off(*WON,*LATER)
    check=dict(cmd="cmd_if",reqs=active,cmdblocks=[deepcopy(reject),[move]])
    page=dict(ani=None,trigger=5,wvarmap=dict(W="dest",X="wipe",Y="remap",Z="back"),cmdblock=[check])
    assert not portal.get("page") or portal["page"]==[page]
    portal["page"]=[page]


def markers(beats):
    intro,=[b for b in beats if b[0]=="M429" and b[1:3]==[16.,9.5]]
    intro[3]=[["G1094","==",False],["G1078","==",True]]+[[n,"==",False] for n in LATER]
    for row in beats:
        if row[0]=="M429" and row[1:3]==[33.,9.5] and ["G1094","==",True] in row[3]:
            # mkGoal treats the first condition as the not-done sentinel.
            # The chapter start has to count as a prerequisite, as on M430.
            row[3]=[[WON[0],"==",False],["G1094","==",True]]+[
                [name,"==",False] for name in (WON[1],*LATER)]
            return
    raise ValueError("M429: the Lion sergeant's marker is missing")
