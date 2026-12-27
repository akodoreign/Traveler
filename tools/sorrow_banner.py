"""Shiro Akodo's west wing, between the history dinner and the debate."""
from copy import deepcopy

from kudo_staging import code, either, event, flag, msg, obj, page, setv, wait
from seal_dance import guard

STEP="G1798"
ACTIVE=[flag("G497",False),flag("G495")]
CAST={120:("EP315",35,45),121:("EP1148",32,43),122:("EP313",35,36)}
WING={17:("CE000",28,42),18:("CE000",28,48),**CAST}
OBJECTIVES=(
    "Check the empty hooks behind the chest in the west wing on 1F.",
    "Approach the Lion general beside Atsuko in the west wing on 1F.",
)


def beat(key,ms):
    return [code(f'::Rokugan.bannerBeat("{key}");'),wait(ms)]


def daises(e):
    # Toturi is in the passage while the accusation is pending. The
    # previous guards for both the greeting and the seal hearing still apply.
    for k in ("#12#","#13#"):
        guard(e,k,"EP313",[flag(STEP,2,"!=")])


def library(e):
    # The envoy cannot be reading upstairs during the accusation.
    guard(e,"#11#","EP315",[flag(STEP,0)])


def check(e):
    for n,(model,x,z) in WING.items():
        a=e.get(f"#{n}#",{})
        if a.get("mdlid")!=model or a.get("pos")!=[x,10,z,2] or STEP not in str(a.get("page")):
            raise ValueError(f"Missing or replaced M511 #{n}")


def retain(fresh,previous):
    if not previous: return
    old=previous["event"]
    if STEP not in str(old.get("#17#")): return
    check(old)
    daises(fresh)
    for n,(model,x,z) in WING.items():
        k=f"#{n}#"
        if n in CAST:
            if k in fresh: raise ValueError(f"Occupied M511 {k}")
        else:
            site=fresh.get(k,{})
            if site.get("mdlid")!=model or site.get("pos")!=[x,10,z,2]:
                raise ValueError(f"Check west wing trigger M511 {k}")
        fresh[k]=deepcopy(old[k])


def install(e):
    trigger=e["#17#"]["page"][0]
    wall=e["#18#"]["page"]
    branch,=trigger["cmdblock"]
    c=branch["cmdblocks"][0]
    if (trigger["trigger"]!=5 or branch["reqs"]!=ACTIVE or len(c)!=6 or
        c[0]!=setv("G497") or c[-1]!=obj(51) or "Sorrow's Path" not in c[1]["text"] or
        "Atsuko" not in c[2]["text"] or [a["name"] for a in c[3:5]]!=["Lion general","Akodo Toturi"] or
        len(wall)!=2 or wall[1]["reqs"]!=[flag("G497")]):
        raise ValueError("Review the west wing before staging the banner")

    # Only the broad approach prompts inspection. Walking round the trigger
    # and looking at the chest first goes straight to the same discovery.
    branch["cmdblocks"][0]=[either([flag(STEP,0)],
        [setv(STEP,1),obj(390),wait(215),*beat("look",1510),msg(OBJECTIVES[0])])]
    for p in wall: p["cmdblock"][:0]=beat("inspect",940)
    discovery=[setv(STEP,1),obj(390),wait(215),*beat("inspect",1370),c[1],*beat("turn",1500),c[2],
               setv(STEP,2),obj(391),wait(270),msg(OBJECTIVES[1])]
    wall.append(page(discovery,[*ACTIVE,flag(STEP,2,"<")],1))
    wall.append(page([msg(OBJECTIVES[1])],[*ACTIVE,flag(STEP,2)],1))

    ruling=[*beat("charge",1490),c[3],*beat("halt",1730),c[4],
            *beat("yield",2020),c[0],setv(STEP,0),c[5],wait(275)]
    for n,(model,x,z) in CAST.items():
        k=f"#{n}#"
        if k in e: raise ValueError("Occupied M511 "+k)
        req=[*ACTIVE,flag(STEP,2,"==" if n==122 else "<=")]
        if n==120: req.append(flag(STEP,1,">="))
        pages=[page([],req,0)]
        if n==121: pages.append(page(ruling,[*ACTIVE,flag(STEP,2)]))
        e[k]=event(n,[x,10,z,2],pages,model)


def apply(maps,gvars):
    row=dict(name="Sorrow's Path banner",type=2,defval=0)
    if gvars.setdefault(STEP,row)!=row: raise ValueError("Occupied "+STEP)
    library(maps["M513"]["event"])
    e=maps["M511"]["event"]
    if not e.get("#17#") or not e.get("#18#"): raise ValueError("Missing west wing trigger")
    if STEP not in str(e["#17#"]): install(e)
    daises(e)
    check(e)


def markers():
    for n,(x,z) in enumerate(((14.,21.),(14.,24.),(16.,21.5))):
        yield ["M511",x,z,[["G497","==",False],["G495","==",True],[STEP,"==",n]]]
