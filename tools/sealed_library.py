"""Haruki's two discoveries, Dreamwalker and the last ledger, Phoenix S07."""
from copy import deepcopy

from kudo_staging import choice, code, either, event, flag, msg, obj, page, setv, wait

STEP="G1752"
TAG="isawa_stacks"
SITES={"M296":(3,4,5,6,7,8,85,86,87,88,89,90,91),"M288":(204,205)}
OPEN=[flag("G671"),flag("G1751",0),flag("G673",False)]
ACTIVE=[*OPEN,flag("G672")]
HIGH=[flag("G650",7,">=")]
OBJECTIVES=(
    "Read the blue scroll in the west stacks, then the red one in the east stacks of the sealed library.",
    "Meet Isawa Uona at the middle shelves of the sealed library.",
    "Read Hayato's report near the sealed library exit.",
    "Hear the names beside the Shrine of the Five Rings in Kyuden Isawa, west of the torii.",
    "Return to Uona's ledger in the sealed library, then see Ashimita at the exit.",
)
MARKER="""    if(pid=="P104" && ::rpgvar["G671"] && !::rpgvar["G673"] && !::rpgvar["G1751"]){
        local n=::rpgvar["G1752"];
        if(n==5){
            // The optional escort is still available, but once the player
            // chooses to walk, lead out to the castle courts, not back inside.
            if(cur=="M296") return ["M296",3.,6.];
            if(cur=="M573") return ["M570",37.,1.];
            if(cur=="M570" || cur=="M568") return ["M515",37.,1.];
            return ["M288",43.5,12.];
        }
        if(cur!="M296" && "M573" in road.dist) return ["M573",23.5,22.5];
        if(n==1) return ["M296",4.,9.5];
        if(n==2) return ["M296",11.5,9.5];
        if(n==3 || n==6) return ["M296",8.,9.];
        if(n==4 || n==7) return ["M296",5.,6.5];
    }"""


def beat(k,ms):
    return [code(f'::Rokugan.stacksBeat("{k}");'),wait(ms)]


def step(n):
    return [*ACTIVE,flag(STEP,n)]


def advance(n,index):
    return [setv(STEP,n),obj(index),msg(OBJECTIVES[index-405])]


def spot(n,x,z,stage,cmds,title,mid="M296",model="CE000",additional=()):
    req=[*step(stage),*additional]
    pg=page([either(deepcopy(req),cmds)],deepcopy(req))
    pg["searchtext"]=title
    e=event(n,[x,2 if mid=="M296" else 4,z,2],[pg],model)
    e.update(reqs0=req,spawndist=5)
    if model=="CE000": e["mdl"]["r"]=[0,1.,0,.68,1.,.57]
    return e


def travel(mid,x,z):
    return dict(cmd="cmd_mapmove",dest=dict(mapid=mid,pos=[x,None,z,0.]),remap=True,wipe=1)


def install(e,shrine):
    p=e["#4#"]["page"][1]
    orig=p["cmdblock"][0]
    c=orig["cmdblocks"][0]
    if (p["trigger"]!=6 or orig["reqs"]!=[flag("G672",False),flag("G671")] or
        len(c)!=33 or c[0]!=setv("G672") or c[11].get("itemid")!="I174" or
        c[17].get("reqs")!=HIGH or c[26].get("playerid")!="P131" or c[26]["slot"] is not None or
        c[28]!=setv("G673") or (c[31]["rvar"],c[32]["rvar"])!=(83,41)):
        raise ValueError("Review the library reward, report, farewell and coast directions")
    # Original G672 was set before the first line. Recover an interrupted
    # scene in place, respecting even the discovery record of a used item.
    has=code("W=::Rokugan.hasDreamwalker();")
    opening=[*OPEN,flag(STEP,0)]
    p.update(reqs=opening,cmdblock=[either(opening,[
        either([flag("G672",False)],[c[0],c[1]]),
        has,either([flag("W")],advance(4,407),advance(1,405))])])
    e["#4#"].update(spawndist=5,reqs0=deepcopy(opening))
    # These were four hovering book icons. The 3D shelving replaces them.
    for i in range(5,9):
        e[f"#{i}#"].update(mdlid="CE000",mdl={"r":[0,.1,0,.1,.1,.1]})
    uona=e["#3#"]
    uona.update(pos=[16,2,18,2],spawndist=5,reqs0=[*ACTIVE,flag(STEP,3,">="),flag(STEP,6,"<=")])
    uona["page"][0]["reqs"]=deepcopy(uona["reqs0"])
    e["#85#"]=spot(85,8,19,1,[
        *beat("souls",1480),c[2],*beat("giver",880),c[3],*beat("fold",1000),setv(STEP,2)
    ],"Blue scroll")
    e["#86#"]=spot(86,23,19,2,[
        *beat("snake",1360),*c[4:7],*beat("roll",970),setv(STEP,3),wait(121),
        *beat("arrive",2570),c[7],obj(406),msg(OBJECTIVES[1])
    ],"Red scroll")
    e["#87#"]=spot(87,16,18,3,[
        *beat("master",920),c[8],c[9],*beat("air",980),c[10],*beat("accept",1660),
        deepcopy(has),either([flag("W",False)],c[11:13]),*advance(4,407)
    ],"Isawa Uona")
    attend=choice("Go to the Shrine of the Five Rings.",[travel("M288",43.5,9.8)],"I'll walk there.")
    back=choice("Return to the sealed library.",[travel("M296",3.,7.25)],"Stay at the shrine.")
    high,low=c[17]["cmdblocks"]
    e["#88#"]=spot(88,10,13,4,[
        *beat("pass",1830),c[13],*beat("smile",1170),*c[14:17],*beat("return",1380),
        either(HIGH,[*high,*advance(6,409)],[*advance(5,408),attend])
    ],"Hayato's report")
    e["#91#"]=spot(91,10,13,5,[msg(OBJECTIVES[3]),deepcopy(attend)],"Go to the reading")
    shrine["#204#"]=spot(204,87,24,5,[
        *beat("names",1790),*low,*beat("bow",2190),*advance(6,409),back
    ],"Hear the names","M288","EP646")
    shrine["#205#"]=spot(205,87,24,6,[deepcopy(back)],"Return to the library",
                         "M288","EP646",additional=[flag("G650",7,"<")])
    e["#89#"]=spot(89,16,18,6,[
        *beat("ledger",1460),*beat("close",1430),c[18],*c[19:22],
        *beat("shelve",2130),c[22],*beat("leave",2900),setv(STEP,7)
    ],"Hoju's ledger")
    e["#90#"]=spot(90,10,13,7,[
        *beat("farewell",950),*c[23:26],c[27],*beat("depart",2040),
        code('W=!!::rpgstat.members.find(@(p) p && p.dataid=="P131");'),
        either([flag("W")],[c[26]]),c[28],setv(STEP,0),*c[29:]
    ],"Shiba Ashimita")


def check(mid,e):
    for n in SITES[mid]:
        if e.get(f"#{n}#",{}).get("memo")!=TAG: raise ValueError(f"Missing staged {mid} #{n}")


def validate(mid,e):
    for n in SITES[mid]:
        key=f"#{n}#"
        if n>=85:
            if key in e: raise ValueError(f"Occupied {mid} {key}")
        elif e[key].get("mdlid")!={3:"EP587",4:"CE000"}.get(n,"EP216"):
            raise ValueError(f"Check library contents at {key}")


def separate_shrine(events):
    # The engine checks contact prompts before talk prompts. Keep the
    # altar's front reach but clear the path to the memorial on its west.
    altar=events["#10#"]
    if altar["pos"]!=[91,4,24,2] or "The shrine of the five rings" not in str(altar):
        raise ValueError("Check the Five Rings altar before placing the reader")
    altar["mdl"]["r"][3]=0.4


def retain(mid,fresh,previous):
    if mid not in SITES or not previous: return
    old=previous["event"]
    if old.get(f"#{SITES[mid][0]}#",{}).get("memo")!=TAG: return
    check(mid,old)
    validate(mid,fresh)
    if mid=="M288": separate_shrine(fresh)
    for n in SITES[mid]:
        key=f"#{n}#"
        fresh[key]=deepcopy(old[key])


def apply(maps,gvars):
    row=dict(type=2,name="The sealed library",defval=0)
    if gvars.setdefault(STEP,row)!=row: raise ValueError("Occupied "+STEP)
    rooms={mid:maps[mid]["event"] for mid in SITES}
    if rooms["M296"]["#4#"].get("memo")!=TAG:
        for mid,e in rooms.items(): validate(mid,e)
        install(rooms["M296"],rooms["M288"])
        for mid,e in rooms.items():
            for n in SITES[mid]: e[f"#{n}#"]["memo"]=TAG
    for mid,e in rooms.items(): check(mid,e)
    separate_shrine(rooms["M288"])
