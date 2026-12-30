"""Restore and stage the encounters following the Shinomen stake."""
from copy import deepcopy
from kudo_staging import code,flag,wait

CALL='::Rokugan.forestRoad('

def beat(key,duration=0):
    cmd=[code(f'{CALL}"{key}");')]
    if duration:cmd.append(wait(duration))
    return cmd

def strip(rows):
    result=[]
    i=0
    while i<len(rows):
        cmd=rows[i]
        i+=1
        if cmd.get("code","").startswith(CALL):
            if i<len(rows) and rows[i]["cmd"]=="cmd_wait":i+=1
            continue
        for arm in cmd.get("cmdblocks",[]):arm[:]=strip(arm)
        result.append(cmd)
    return result

def original(room):
    before=deepcopy(room)
    for e in before["event"].values():
        for p in e.get("page",[]):
            if p.get("cmdblock"):p["cmdblock"][:]=strip(p["cmdblock"])
    return before

def route(room,key):
    return room["event"][key]["page"][0]["cmdblock"][0]["cmdblocks"][0]

def with_guide(item,key,duration):
    lead=beat(key,duration)
    if item["cmd"]!="cmd_if":
        assert item["name"]=="Stich'Kik"
        return lead+[item]
    assert flag("G1178") in item["reqs"]
    arm=item["cmdblocks"][0]
    assert arm[0]["name"]=="Stich'Kik"
    arm[:0]=lead
    return [item]

def naga(room):
    path=route(room,"#3#")
    assert len(path)==6 and path[0]["lvar"]=="G1179"
    assert path[2]["name"]=="Sayo" and path[3]["reqs"]==[flag("G1153")]
    path[3]["cmdblocks"][0][:0]=beat("mountain",854)
    assert "pearl-and-bronze" in path[4]["text"]
    path[:]=[path[0],*beat("trace",1480),path[1],*beat("awaken",1032),
             path[2],path[3],*beat("bow",1982),path[4],*beat("slip",1438),
             *with_guide(path[5],"word",869),*beat("end")]

SCENES={"M447":naga}

def stage(maps):
    for mid,fn in SCENES.items():
        room=maps.get(mid)
        if not room:continue
        prior=original(room)
        if prior!=room:continue
        fn(room)
        assert original(room)==prior,mid
