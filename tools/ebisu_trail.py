"""Let Ebisu show the successful Charm route without granting the marker early."""
from copy import deepcopy
from kudo_staging import code


LINE="Ebisu draws the way in the mud with a stick: off the forest path, toward the sound of water. (The waterfall glade is marked.)"
DRAW=code('::Rokugan.ebisuTrail("draw");')
END=code('::Rokugan.ebisuTrail("end");')
CLEAR=code("::rpgstage.searchpush = 0;")


def success(room):
    actor=room["event"]["#9#"]
    assert actor["mdlid"]=="EP460" and actor["reqs0"]==[dict(lvar="G303",op="==",rvar=True)]
    first,known=actor["page"]
    assert known["reqs"]==[dict(lvar="G322",op="==",rvar=True)]
    check,gate=first["cmdblock"][:2]
    yes=[dict(lvar="W",op="==",rvar=True)]
    assert 'members.find' in check["code"] and '"P101"' in check["code"] and gate["reqs"]==yes
    menu,=gate["cmdblocks"][0]
    guard,=menu["cmdblocks"][1]
    assert guard["reqs"]==[dict(lvar="G330",op="<=",rvar=0)]
    question,roll,branch=guard["cmdblocks"][1]
    assert question["name"]=="Kakita Rensei" and roll["code"]=="W = ::Rokugan.roll( 70);" and branch["reqs"]==yes
    win=branch["cmdblocks"][0]
    assert win[0]["name"]=="Ebisu" and win[-1]==dict(cmd="cmd_compute",lvar="G322",op="=",rvar=True)
    return win


def apply(room,stage):
    group=success(room)
    before=[group[0],next(c for c in group if c.get("text")==LINE),group[-1]]
    after=[before[0],DRAW,before[1],END,before[2]]
    if group not in (before,after):raise ValueError("Unexpected Ebisu directions")
    # Senta and Tokichi occasionally pass through the same Check range.
    # Finish only Ebisu's Check, leaving the next press free to talk to them.
    opening,repeat=(p["cmdblock"] for p in room["event"]["#9#"]["page"])
    assert repeat[0].get("name")=="Ebisu" and repeat[0].get("text")=="Found it by the waterfall. Shiny. Want sake..."
    if (opening[2:],repeat[1:]) not in (([],[]),([CLEAR],[CLEAR])):
        raise ValueError("Unexpected Ebisu Check release")
    group[:]=deepcopy(after if stage else before)
    opening[2:]=[deepcopy(CLEAR)] if stage else []
    repeat[1:]=[deepcopy(CLEAR)] if stage else []


def stage(maps):
    if "M202" in maps:apply(maps["M202"],True)


def original(room,mid):
    copy=deepcopy(room)
    if mid=="M202":apply(copy,False)
    return copy
