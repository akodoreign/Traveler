"""Pick up town and island errand items at the original map triggers."""
from copy import deepcopy

from kudo_staging import code,flag,setv

SITES={f"M{mid}":("#81#" if mid==642 or 750<=mid<=754 else "#80#" if mid<750 else "#78#",
                  f"I{537+n}",f"G{1508+n*3}",f"G{1509+n*3}")
       for n,mid in enumerate((*range(630,653),*range(750,761)))}
HOOKS={0:"reach",1:"lift",4:"end"}


def cue(key):
    return code(f'::Rokugan.islandFind("{key}");')


def apply_to(room,mid,enable):
    name,item,taken,found=SITES[mid]
    event=room["event"][name]
    page,=event["page"]
    commands=page["cmdblock"]
    existing=[cue(k) for k in HOOKS.values()]
    base=[c for c in commands if c not in existing]
    # Match the pickup created by migrate_fetch_quest_items. In particular
    # the marker generator searches the top-level commands for setf(found).
    legacy=len(base)==3
    if (event["pos"][:3]!=[89,4,47] or page["trigger"]!=1
        or event["reqs0"]!=[flag(taken),flag(found,False)] or len(base) not in (3,5)
        or base[0]["cmd"]!="cmd_showmsg" or base[-1]["cmd"]!="cmd_showmsg"
        or (not legacy and (base[2]["cmd"]!="cmd_showmsg"
            or base[1]!={"cmd":"cmd_itemop","itemid":item,"LV":1,"num":1,"op":0}))
        or base[-2]!=setv(found)):
        raise ValueError(f"Check island errand {item} at {mid} {name}")
    # Legacy pickup rows lack itemop + notice. The migration inserts both
    # immediately before setf(found), between lift and end either way.
    hooks={0:"reach",1:"lift",2:"end"} if legacy else HOOKS
    new=[]
    for n,c in enumerate(base):
        if n in hooks:new.append(cue(hooks[n]))
        new.append(c)
    if commands not in (base,new):
        raise ValueError(f"Partial island pickup on {mid} {name}")
    commands[:]=new if enable else base


def stage(maps):
    for mid in SITES:
        if mid in maps:apply_to(maps[mid],mid,True)


def original(room,mid):
    room=deepcopy(room)
    if mid in SITES:apply_to(room,mid,False)
    return room
