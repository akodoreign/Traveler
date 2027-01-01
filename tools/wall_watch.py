"""M100's opening alarm. Keep combat, guest and dawn commands wholly on the page."""
from copy import deepcopy

from kudo_staging import code,flag

PREFIX="::Rokugan.wallWatch("
BEFORE=("drum","wall","night","spear","friends","count","thirteen","hat","straw",
        "fashion","hooks","left","guard","safe")
AFTER=("fall","laugh","answer","wound","started","bind","case","oiled","worse",
       "map","years","minutes","eases","sleep","watch","someone","dawn")
CUES=(*BEFORE,"end",*AFTER,"end")


def cue(key):
    return code(PREFIX+f'"{key}");')


def rows(room):
    p=room["event"]["#5#"]["page"][1]
    branch,=p["cmdblock"]
    if (p["trigger"]!=6 or p["reqs"]!=[flag("G010",False)] or
            branch["cmd"]!="cmd_if" or branch["reqs"]!=p["reqs"]):
        raise ValueError("Review the original Wall opening guard")
    arm,=branch["cmdblocks"]
    return arm


def project(room,active):
    arm=rows(room)
    plain=[c for c in arm if not c.get("code","").startswith(PREFIX)]
    # _script_edits inserts the explanatory sentence immediately before
    # Ryoichi's "thirty years". Hold the same angle over both map lines.
    extra=int(len(plain)==41 and plain[31].get("text","").startswith("The map shows one road"))
    if (len(plain)!=40+extra or plain[0]!={"cmd":"cmd_compute","lvar":"G010","op":"=","rvar":True}
            or [plain[i].get("playerid") for i in (15,16,18,19)]!=["P120","P121"]*2
            or plain[17]["cmd"]!="cmd_battle1" or plain[17].get("gid")!=1 or plain[17].get("mapid")!="M001"
            or plain[-1]["cmd"]!="cmd_mapmove" or plain[-1]["dest"]["mapid"]!="M110"
            or 'bustHold' not in plain[23].get("code","") or 'bustHold' not in plain[-3].get("code","")):
        raise ValueError("Review the original Wall guest, combat or dawn commands")
    for i,start in ((1,"Rain."),(4,"Torches"),(11,"Grappling hooks"),(20,"The last goblin"),
                    (26,"Hiruma Ryoichi wraps"),(30,"You still look"),(31+extra,"Your father spent"),
                    (-2,"Dawn.")):
        if not plain[i].get("text","").startswith(start):
            raise ValueError(f"Review the Wall opening at {i}")
    pos=[*range(1,16),20,21,22,23,*range(25,32),*range(32+extra,37+extra),38+extra,39+extra]
    cues=dict(zip(pos,CUES,strict=True))
    result=[]
    for i,c in enumerate(plain):
        if i in cues:result.append(cue(cues[i]))
        result.append(c)
    if arm not in (plain,result):raise ValueError("Incomplete Wall watch sequence")
    arm[:]=result if active else plain


def stage(maps):
    if "M100" in maps:project(maps["M100"],True)


def original(room,mid):
    raw=deepcopy(room)
    if mid=="M100":project(raw,False)
    return raw
