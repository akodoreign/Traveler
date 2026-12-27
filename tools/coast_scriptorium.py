"""Phoenix Howl. Keep the east road closed until Haruki has heard the witnesses."""
from copy import deepcopy

from kudo_staging import code, either, event, flag, go, msg, obj, page, setv, wait

STEP="G1753"
ROOM="M338"
TITLE="Coast temple - scriptorium"
TAG="temple_scriptorium"
SITES={3:"CE000",4:"EP580",146:None,147:None}
OPEN=[flag("G673"),flag("G683",False)]
OBJECTIVES=(
    "Enter the two-storey temple west of the inn in the coast town.",
    "Examine last night's unfinished copy at the west desk in the temple scriptorium.",
    "Ask Asako Keiki about the empty bookstand on the east side of the scriptorium.",
    "Meet Doji Hayato outside, between the temple and the inn.",
)
MARKER="""    if(pid=="P104" && ::rpgvar["G673"] && !::rpgvar["G683"]){
        local n=::rpgvar["G1753"];
        if(cur=="M338"){
            if(n==2) return [cur,5.5,9.];
            if(n==3) return [cur,14.5,9.5];
            return [cur,10.,3.75];
        }
        if(!n && "M297" in road.dist) return ["M297",40.,10.];
        if(n && "M297" in road.dist)
            return n==4 ? ["M297",25.5,10.5] : ["M297",21.,12.];
    }"""


def step(n):
    return [*OPEN,flag(STEP,n)]


def guide(n):
    return [setv(STEP,n),obj(409+n),msg(OBJECTIVES[n-1])]


def beat(k,ms):
    return [code(f'::Rokugan.scribeBeat("{k}");'),wait(ms)]


def point(n,x,z,text,req,cmds,mdl="CE000",y=2):
    pg=page([either(deepcopy(req),cmds)],deepcopy(req))
    pg["searchtext"]=text
    e=event(n,[x,y,z,2],[pg],mdl)
    if mdl=="CE000": e["mdl"]["r"]=[0,.98,0,.8,1.,.62]
    e.update(reqs0=deepcopy(req),spawndist=5)
    return e


def install(town,base):
    opening=town["#3#"]["page"][1]
    prev=opening["cmdblock"][0]
    c=prev["cmdblocks"][0]
    if (len(c)!=24 or prev["reqs"]!=list(reversed(OPEN)) or
        c[0]!=setv("G683") or c[18]!=setv("G683") or c[2].get("rvar")!=192 or
        c[12]["reqs"]!=[flag("G623")] or c[13]["reqs"]!=[flag("G622"),flag("G623",False)] or
        c[19].get("code")!='::rpgvar["G1398"] = 1084;' or c[23].get("rvar")!=84):
        raise ValueError("Check Howl opening, midnight and save continuation")
    # The original first command opened the cliffs on arrival. The second
    # G683 write, after the escort offer, now opens them at the proper time.
    req=step(0)
    opening.update(reqs=req,cmdblock=[either(req,[*c[1:5],*guide(1)])])
    town["#3#"].update(reqs0=deepcopy(req),spawndist=5)
    # Keiki moves from the temple steps to meet Haruki inside as soon
    # as the temple opens, until the existing G698 cutoff.
    before=town["#4#"]
    inside=deepcopy(before["reqs0"])
    before["reqs0"]=[*inside,flag("G673",False)]
    before["page"][0]["reqs"]=deepcopy(before["reqs0"])
    town["#146#"]=point(146,42,24,"Enter the scriptorium",[flag("G673")],[
        either(step(1),guide(2)),go(ROOM,10.,5.5)
    ],y=4)
    # Keep the old G1398 wrapper on the coast. Loading at the original
    # checkpoint must find just the directions, without replaying the join.
    town["#147#"]=point(147,51,21,"Doji Hayato",step(4),[
        *beat("report",1480),c[14],*beat("road",1250),c[15],
        *c[16:19],setv(STEP,0),*c[19:]
    ],y=4)
    for n in SITES: town[f"#{n}#"]["memo"]=TAG
    room={k:deepcopy(v) for k,v in base.items() if k!="event"}
    room.update(name=TITLE,size=[40,64,34])
    room["camwork"].update(viewport=9.8,hpb=[0,34,0],yoffs=.75)
    e=room["event"]={k:deepcopy(v) for k,v in base["event"].items() if v.get("moveaction")=="rt_follow"}
    if any(f"#{n}#" in e for n in range(1,7)): raise ValueError("Check escort slots in scriptorium")
    e["#1#"]=event(1,[20,2,7.5,0],[page([go("M297",21.,10.5)])])
    e["#1#"]["page"][0]["searchtext"]="Return to the temple steps"
    e["#1#"].update(spawndist=5,memo=TAG)
    e["#1#"]["mdl"]["r"]=[0,1.,.3,1.27,1.,.78]
    e["#2#"]=point(2,11,18,"Last night's copy",step(2),[
        *beat("ink",2540),c[5],*beat("binding",1680),*guide(3)
    ])
    e["#3#"]=point(3,29,19,"Asako Keiki",step(3),[
        *beat("loss",1260),c[6],*beat("missing",1220),*c[7:10],
        *beat("take",5320),*beat("answer",870),*c[10:14],*guide(4)
    ])
    for n,x,z,model,req in [(4,11,20.2,"EP564",[]),(5,17,20.2,"EP646",[]),
                             (6,29,19,"EP580",inside)]:
        node=event(n,[x,2,z,2],[page([],req,0)],model)
        node.update(spawndist=5,reqs0=deepcopy(req))
        e[f"#{n}#"]=node
    return room


def validate(e):
    for n,model in SITES.items():
        key=f"#{n}#"
        if (model is None and key in e) or (model and e.get(key,{}).get("mdlid")!=model):
            raise ValueError("Review coast temple "+key)


def check(e):
    for n in SITES:
        if e.get(f"#{n}#",{}).get("memo")!=TAG: raise ValueError(f"Missing temple event {n}")


def retain(mid,fresh,previous):
    if mid!="M297" or not previous: return
    old=previous["event"]
    if old.get("#3#",{}).get("memo")!=TAG: return
    check(old)
    validate(fresh)
    for n in SITES: fresh[f"#{n}#"]=deepcopy(old[f"#{n}#"])


def apply(maps,gvars):
    row=dict(type=2,name="Coast temple scriptorium",defval=0)
    if gvars.setdefault(STEP,row)!=row: raise ValueError("Occupied "+STEP)
    town=maps["M297"]["event"]
    if town["#3#"].get("memo")!=TAG:
        validate(town)
        if ROOM in maps: raise ValueError("Occupied "+ROOM)
        maps[ROOM]=install(town,maps["M296"])
    check(town)
    room=maps.get(ROOM,{})
    if room.get("name")!=TITLE or any(f"#{n}#" not in room["event"] for n in range(1,7)):
        raise ValueError("Review coast temple room")