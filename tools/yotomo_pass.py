"""Avoid a dead-end first visit to the vat chamber around the powder guards."""
from copy import deepcopy
from kudo_staging import flag, msg

CUE="Go back to the three guards by the powder kegs. The passage won't be safe until they're gone."


def warning():
    step=dict(cmd="cmd_move",dirbase=0,movespd=3,movetype="walk",playani=True,pos=[0,-4.0],wait=True,who=1)
    page=dict(ani={"id":"stand"},trigger=5,memo="",moveaction="stop",movespd=4,
              pararun=False,reqs=None,standani=None,cmdblock=[msg(CUE),step])
    # The fitted door is two cells inside the original mouth. Stay clear of
    # the separate landing at #2 so old saves in the chamber can walk out.
    return dict(role="custom",pos=[84,3,46,0],mdl={"r":[0,1.,0,1.75,1.5,.85]},
                col=0,flags=1,spawndist=5,name="*custom-86",mdlid="CE000",
                reqs0=[flag("G980",False)],page=[page])


def project(room,active):
    events=room["event"]
    gate=events["#85#"]
    clear=[flag("G980")]
    guard=events["#6#"]["page"][0]["cmdblock"][0]
    if (gate["role"]!="portal" or gate["dest"]!={"mapid":"M398","evid":1}
            or gate["pos"] not in ([84,3,48,0],[84,3,46,0])
            or events["#2#"]["pos"]!=[84,3,42,0]
            or guard["reqs"]!=[flag("G980",False)]
            or guard["cmdblocks"][0][-1].get("gid")!=123):
        raise ValueError("Review the Yotomo cave crossings")
    if "#86#" in events or "reqs0" in gate:
        if events.get("#86#")!=warning() or gate.get("reqs0")!=clear:
            raise ValueError("Inconsistent vat passage")
    if active:
        gate["reqs0"]=clear
        events["#86#"]=warning()
    else:
        gate.pop("reqs0",None)
        events.pop("#86#",None)


def stage(maps):
    if "M397" in maps:project(maps["M397"],True)


def original(room,mid):
    raw=deepcopy(room)
    if mid=="M397":project(raw,False)
    return raw
