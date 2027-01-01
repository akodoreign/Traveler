"""The deepest Hida cell. Leave the encounter, choices and return journey in the event."""
from copy import deepcopy
from kudo_staging import code,flag


def cue(key):
    return code(f'::Rokugan.filedChains("{key}");')


OPEN=("rock","borrowed","strings","beauty","warning","end")
RETURN=("bind","afraid")
STAGED=tuple(map(cue,(*OPEN,*RETURN,"spare","mercy")))


def project(room,active):
    events=room["event"]
    if [events[f"#{n}#"]["mdlid"] for n in (2,3,4)]!=["EP113","EP429","EP113"]:
        raise ValueError("Review the cast in the deepest cell")
    page=events["#5#"]["page"][0]
    branch,=page["cmdblock"]
    if page["trigger"]!=5 or branch["reqs"]!=[flag("G227",False)]:
        raise ValueError("Review the donjon entrance")
    rows,=branch["cmdblocks"]
    plain=deepcopy([c for c in rows if c not in STAGED])
    if (len(plain)!=13 or plain[0].get("lvar")!="G227" or
        not plain[1].get("text","").startswith("A servant, dull-eyed") or
        [plain[i].get("name") for i in (2,3,4)]!=["Maho Puppet","Hiruma Natsuko","Maho Puppet"] or
        plain[6].get("cmd")!="cmd_battle1" or plain[6].get("gid")!=14 or
        plain[6].get("mapid")!="M001" or "re-chain" not in plain[7].get("text","") or
        plain[8].get("name")!="Servant" or plain[9].get("cmd")!="cmd_choices" or
        plain[10].get("lvar")!="G214" or plain[12].get("dest",{}).get("mapid")!="M504"):
        raise ValueError("Review X014 and the morning transfer")
    yes,no=plain[9]["cmdblocks"]
    for arm in (yes,no):
        arm[:]=[c for c in arm if c not in STAGED]
    if (len(yes)!=3 or [c.get("lvar") for c in yes[:2]]!=["G215","G060"] or
        "Honor" not in yes[2].get("text","") or len(no)!=1 or
        "kindest" not in no[0].get("text","")):
        raise ValueError("Review the two fates of the servant")
    staged=deepcopy(plain)
    yes,no=staged[9]["cmdblocks"]
    yes.insert(2,cue("spare"))
    no.insert(0,cue("mercy"))
    staged.insert(10,cue("end"))
    for i,k in reversed(list(enumerate((*OPEN,*RETURN),1))):
        staged.insert(i,cue(k))
    if rows not in (plain,staged):
        raise ValueError("Partly staged cell")
    rows[:]=staged if active else plain


def stage(maps):
    if "M150" in maps:project(maps["M150"],True)


def original(room,mid):
    raw=deepcopy(room)
    if mid=="M150":project(raw,False)
    return raw
