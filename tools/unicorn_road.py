"""Keep Tamotsu's latest case objective when he visits the rice camp late."""
from copy import deepcopy
from kudo_staging import either, flag, msg, setv

BOARD=msg("Objective: the case board in the Welcome Road inn. Three grievances are open.")
OBJECTIVE=dict(setv("G1227",136),desc="RT objective")


def _camp(room,active):
    event=room["event"]["#2#"]
    page=event["page"][0]
    scene,=page["cmdblock"]
    if page["trigger"]!=5 or scene["reqs"]!=[flag("G969",False),flag("G968")]:
        raise ValueError("Review refugee camp gate")
    rows=scene["cmdblocks"][0]
    i=rows.index(setv("G989"))+1
    if rows[i-2]!=setv("G971") or [c.get("gid") for c in rows if c["cmd"]=="cmd_battle1"]!=[122]:
        raise ValueError("Review refugee camp victory")
    # The objective pass attaches the setter to the original narration.
    # After one case the board is still useful, but three are no longer open.
    # The second case already gave Miyahana's directions or a later objective.
    old=rows[i:]
    tail=old[0]["cmdblocks"][0] if len(old)==1 and old[0]["cmd"]=="cmd_if" else old
    guard=[either([flag("G975",1,"<")],tail,
                  [either([flag("G975",1)],[setv("G1227",136)])])]
    if tail not in ([BOARD],[BOARD,OBJECTIVE]) or old not in (tail,guard):
        raise ValueError("Review the case board objective after camp")
    rows[i:]=guard if active else tail


def stage(maps):
    if "M389" in maps:
        _camp(maps["M389"],True)


def original(room,mid):
    room=deepcopy(room)
    if mid=="M389":
        _camp(room,False)
    return room
