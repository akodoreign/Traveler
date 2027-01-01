"""Castle odd jobs. Stage the existing sound, discovery, item and reminder in place."""
from copy import deepcopy

from kudo_staging import code,flag,setv

# Eight castle families. Each quartet is a seal, incense, supplies, records.
MAPS=(540,542,536,504, 551,553,547,509, 562,564,558,514, 573,575,569,519,
      584,586,580,524, 595,597,591,529, 606,608,602,534, 617,619,613,627)
PICK=(81,83,85,114, 81,81,81,109, 81,81,83,106, 83,82,81,107,
      86,94,85,104, 82,81,81,106, 81,81,81,100, 81,82,81,100)
MOVED={"M575":"EP564","M595":"EP679","M619":"EP678"}
HEDGES=("M584","M586")
SOUND=("SE376","SE377","SE337","SE378")
SITES={}
for i,room in enumerate(MAPS):
    gate=1400+6*(i//4)+3*(i%2)+(60 if i%4>=2 else 0)
    SITES["M"+str(room)]=(f"#{PICK[i]}#",f"I{505+i}",f"G{gate}",f"G{gate+1}")


def cue(key):
    return code(f'::Rokugan.castleFind("{key}");')


def position(mid,enabled=True):
    if MAPS.index(int(mid[1:]))%4==3:return [44,10,24]
    if enabled and mid in HEDGES:return [56,4,25 if mid=="M586" else 20]
    return [60 if enabled and mid in MOVED else 56,4,22]


def apply_to(room,mid,enable):
    key,item,take,found=SITES[mid]
    n=int(item[1:])-505
    event=room["event"][key]
    prop=room["event"][f"#{PICK[n]-1}#"]
    page,=event["page"]
    cues=[cue(k) for k in ("reach","lift","end")]
    commands=page["cmdblock"]
    base=[c for c in commands if c not in cues]
    audio={"cmd":"cmd_snd","sndid":SOUND[n%4],"who":2,"ch":0,"vol":100}
    # Either order with migrate_fetch_quest_items. That pass adds audio
    # at the start and itemop + the pickup notice before setf(found).
    start=int(base[0]==audio)
    text=base[start:]
    accepted=[position(mid),position(mid,False)]
    if (page["trigger"]!=1 or prop["page"][0]["memo"]!="prop"
        or event["reqs0"]!=[flag(take),flag(found,False)] or prop["reqs0"]!=event["reqs0"]
        or prop["pos"][:3]!=event["pos"][:3] or event["pos"][:3] not in accepted
        or len(text) not in (3,5) or text[0]["cmd"]!="cmd_showmsg" or text[-1]["cmd"]!="cmd_showmsg"
        or text[-2]!=setv(found) or (len(text)==5 and (
            text[1]!={"cmd":"cmd_itemop","itemid":item,"LV":1,"num":1,"op":0}
            or text[2]["cmd"]!="cmd_showmsg"))):
        raise ValueError(f"Check castle pickup {mid} {item}")
    staged=base[:start]+[cues[0],text[0],cues[1]]+text[1:-1]+[cues[2],text[-1]]
    if commands not in (base,staged):raise ValueError(f"Partial castle pickup in {mid}")
    commands[:]=staged if enable else base
    if mid in MOVED:
        neighbor=room["event"]["#8#"]
        if neighbor["mdlid"]!=MOVED[mid] or neighbor["pos"][:3]!=position(mid,False):
            raise ValueError(f"Check overlapping character in {mid}")
        # The short-range Check cylinder has radius .8 and takes priority
        # over character interactions. The usual 1.5 m half-width reached
        # all the way back into the approach to the neighboring minigame.
        bounds=event["mdl"]["r"]
        if bounds[3] not in (1.5,.68) or bounds[4:]!=[3.,1.]:
            raise ValueError(f"Check castle pickup extent in {mid}")
        bounds[3]=.68 if enable else 1.5
    if mid in MOVED or mid in HEDGES:
        # Keep every character in place. Move just the prop and its Check
        # two metres east of a minigame or into an open lane past the hedge.
        for obj in (event,prop):
            obj["pos"]=position(mid,enable)+obj["pos"][3:]


def stage(maps):
    for mid in SITES:
        if mid in maps:apply_to(maps[mid],mid,True)


def original(room,mid):
    room=deepcopy(room)
    if mid in SITES:apply_to(room,mid,False)
    return room
