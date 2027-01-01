"""Stage the two Coast Road discoveries at their original Check positions."""
from copy import deepcopy
from kudo_staging import code,either,flag,msg,setv

CHECK=code('W = !!::rpgstat.members.find( @( a) a && a["dataid"] == "P100");')


def cue(name):
    return code(f'::Rokugan.wallShore("{name}");')


ALT={
    "Natsuko swings over": "You swing over the edge, find a toehold and drop onto the ledge. A fisherman's bow, wrapped in oilcloth, never collected.",
    "Natsuko follows": "You follow the trail into the hollow. The boars were waiting for you.",
    "Natsuko backs": "You back out of the hollow, bruised. The boars don't follow. Yet.",
}


def traveler(line):
    text,=(v for prefix,v in ALT.items() if line["text"].startswith(prefix))
    return [deepcopy(CHECK),either([flag("W")],[line],[msg(text)])]


def sections(room,eid):
    first,later=room["event"][eid]["page"]
    return first["cmdblock"],later["cmdblock"]


def add(room,eid):
    first,later=sections(room,eid)
    ledge=eid=="#7#"
    gate="G296" if ledge else "G295"
    if len(first)!=2 or len(later)!=1 or first[1]["cmd"]!="cmd_choices":
        raise ValueError("Review the two Coast Road choices at "+eid)
    yes,no=first[1]["cmdblocks"]
    if no or first[1]["text1"]!=("Leave it." if ledge else "Leave them be."):
        raise ValueError("Check the Leave option at "+eid)
    first[:1]=[cue("ledge" if ledge else "tracks"),first[0],cue("end")]
    later[:]=[cue("bare" if ledge else "quiet"),later[0],cue("end")]
    if ledge:
        if len(yes)!=4 or yes[1]["itemid"]!="W104" or yes[-1]!=setv(gate):
            raise ValueError("Review the ledge reward")
        yes[:1]=[cue("descent"),*traveler(yes[0]),cue("bow"),cue("end")]
    else:
        if (len(yes)!=3 or yes[1]["gid"]!=26 or yes[1]["losefunc"]!=1 or
            yes[2]["reqs"]!=[dict(lvar="RESULT",op="==",rvar=1)]):
            raise ValueError("Review the hollow battle")
        win,loss=yes[2]["cmdblocks"]
        if (len(win)!=6 or win[1]["amount"]!=150 or win[3]["itemid"]!="I101"
            or win[3]["num"]!=2 or win[-1]!=setv(gate) or len(loss)!=1):
            raise ValueError("Review the pack reward")
        yes[:1]=[cue("trail"),*traveler(yes[0]),cue("end")]
        win[:1]=[cue("pack"),win[0],cue("end")]
        loss[:]=[cue("withdraw"),*traveler(loss[0]),cue("end")]


def remove(room,eid):
    first,later=sections(room,eid)
    ledge=eid=="#7#"
    if first[0]!=cue("ledge" if ledge else "tracks"):return
    snapshot=deepcopy((first,later))
    first[:3]=[first[1]]
    later[:3]=[later[1]]
    yes=first[1]["cmdblocks"][0]
    yes[:5 if ledge else 4]=[yes[2]["cmdblocks"][0][0]]
    if not ledge:
        win,loss=yes[2]["cmdblocks"]
        win[:3]=[win[1]]
        loss[:4]=[loss[2]["cmdblocks"][0][0]]
    check={"event":{eid:deepcopy(room["event"][eid])}}
    add(check,eid)
    if sections(check,eid)!=snapshot:
        raise ValueError("Partial Coast Road projection at "+eid)


def stage(maps):
    if "M102" not in maps:return
    for eid in ("#7#","#8#"):
        remove(maps["M102"],eid)
        add(maps["M102"],eid)


def original(room,mid):
    out=deepcopy(room)
    if mid=="M102":
        for eid in ("#7#","#8#"):remove(out,eid)
    return out
