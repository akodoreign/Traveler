"""Oni no Kuzushi in the estate cellar. One week before the library opens."""
from copy import deepcopy

from kudo_staging import choice, code, either, event, flag, msg, obj, page, setv, wait

TAG="kuzushi_seal"
DUE,STEP="G1750","G1751"
SITES={"M295":(3,80,81),"M573":(8,9,93,94)}
FIGHT=[flag("G671",False),flag("G669")]
MEND=[flag("G671"),flag(STEP,1)]
BOUND=[flag("G671"),flag(STEP,2)]
OPEN=[flag("G671"),flag(STEP,0)]
OBJECTIVES=(
    "Follow the east passage under the Mieko estate. Face Kuzushi at the cracked jade seal.",
    "Mend the broken jade in the east chamber of the Mieko cellar.",
    "Wait by the bound library door in Kyuden Isawa's Archive Court or return when the fever lifts.",
    "Enter the library through the unbound door in the west of the Archive Court.",
)
MARKER="""    if(pid=="P104" && !::rpgvar["G673"]){
        local v=::rpgvar;
        if(((v["G669"] && !v["G671"]) || v["G1751"]==1) && "M295" in road.dist)
            return ["M295",42.,10.];
        if(v["G671"] && v["G1751"]==2 && "M573" in road.dist)
            return ["M573",23.5,22.];
        if(v["G671"] && !v["G672"] && cur=="M573") return ["M573",23.5,22.5];
    }"""


def beat(k,ms):
    return [code(f'::Rokugan.kuzushiBeat("{k}");'),wait(ms)]


def mark(n):
    return [obj(n),msg(OBJECTIVES[n-401])]


def spot(n,pos,reqs,cmds,title):
    p=page(cmds,deepcopy(reqs))
    p["searchtext"]=title
    a=event(n,pos,[p])
    a["reqs0"]=deepcopy(reqs)
    return a


def cellar(e):
    old=e["#3#"]
    branch=old["page"][0]["cmdblock"][0]
    c=branch["cmdblocks"][0]
    if (old["pos"]!=[15,2,15,2] or branch["reqs"]!=FIGHT or len(c)!=18 or
        c[0]!=c[11] or c[11]!=setv("G671") or c[7]["reqs"]!=[flag("G661")] or
        c[-1]["dest"]["mapid"]!="M573"):
        raise ValueError("Check the Kuzushi battle and archive landing")
    # The stock touch opener set the victory flag before the battle. Keep
    # one write after the winning continuation. Old G671 saves are victories.
    branch["cmdblocks"][0]=[
        *beat("breath",1360),*c[1:7],*beat("roar",820),c[7],
        *beat("wound",870),*c[8:10],*beat("collapse",3060),
        c[11],setv(STEP,1),*mark(402)]
    e["#3#"]=spot(3,[84,2,20,2],FIGHT,[branch],"Kuzushi")
    e["#80#"]=spot(80,[84,2,20,2],MEND,[
        *beat("kneel",1260),*beat("close",2950),c[10],
        code('::Rokugan.startFeverWeek();'),setv(STEP,2),c[12],*mark(403),*c[13:]],"Mend the seal")
    start=[*FIGHT,flag("G1227",82)]
    e["#81#"]=event(81,[12,2,14,2],[page([obj(401)],start,6)])
    e["#81#"].update(reqs0=deepcopy(start),spawndist=5)


def archive(e):
    door=e["#8#"]
    sign=e["#9#"]["page"]
    if (door["dest"]!={"evid":1,"mapid":"M296"} or door["reqs0"]!=[flag("G671")] or
        sign[1]["reqs"]!=[flag("G671")] or len(sign)<4):
        raise ValueError("Check the archive entrance and court evidence")
    door["reqs0"]=deepcopy(OPEN)
    sign[1]["reqs"]=deepcopy(OPEN)
    # The old wide Check could also run from directly in front of the door.
    e["#9#"]["mdl"]["r"][3]=.42
    # The trial's two later pages keep their original predicates and priority.
    unbind=[*beat("release",1590),setv(STEP,0),setv(DUE,0),*mark(404)]
    e["#94#"]=spot(94,[47,4,44,0],BOUND,[
        code('W=::Rokugan.feverWeekReady();'),
        either([flag("W")],deepcopy(unbind),[
            choice("Wait here until the fever ends.",[
                *beat("wait",910),code("::Rokugan.finishFeverWeek();"),wait(640),
                *unbind],"Come back later.")])],"Library bindings")
    # The far Check extends 1.25 m sideways and can also fire from the
    # evidence box. Match its near Check and leave the two approaches clear.
    e["#94#"]["page"][0]["trigger"]=1
    e["#94#"]["mdl"]["r"]=[0,1.,0,.43,1.,1.]
    stale=[*OPEN,flag("G672",False),flag("G673",False),flag("G1227",82)]
    e["#93#"]=event(93,[47,4,42,0],[page([obj(404)],stale,6)])
    e["#93#"].update(reqs0=deepcopy(stale),spawndist=5)


def check(mid,e):
    if any(e.get(f"#{n}#",{}).get("memo")!=TAG for n in SITES[mid]):
        raise ValueError("Incomplete Kuzushi sequence on "+mid)


def validate(mid,e):
    src={"M295":("CE000",),"M573":(None,"CE000")}[mid]
    for i,n in enumerate(SITES[mid]):
        k=f"#{n}#"
        if (i>=len(src) and k in e) or (i<len(src) and (k not in e or e[k].get("mdlid")!=src[i])):
            raise ValueError("Check "+mid+" "+k+" before installing the seal")


def retain(mid,fresh,previous):
    if mid not in SITES or not previous: return
    old=previous["event"]
    if old[f"#{SITES[mid][0]}#"].get("memo")!=TAG: return
    check(mid,old)
    validate(mid,fresh)
    for n in SITES[mid]:
        k=f"#{n}#"
        fresh[k]=deepcopy(old[k])


def apply(maps,gvars):
    for k,label in [(DUE,"Fever week: due second"),(STEP,"Kuzushi: broken seal and archive bindings")]:
        row=dict(type=2,name=label,defval=0)
        if gvars.setdefault(k,row)!=row: raise ValueError("Occupied "+k)
    for mid,fn in [("M295",cellar),("M573",archive)]:
        e=maps[mid]["event"]
        if e[f"#{SITES[mid][0]}#"].get("memo")!=TAG:
            validate(mid,e)
            fn(e)
            for n in SITES[mid]: e[f"#{n}#"]["memo"]=TAG
        check(mid,e)
