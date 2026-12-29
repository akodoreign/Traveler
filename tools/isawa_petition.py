"""Phoenix S03, by way of the petition mat, the clerk and the keep steps."""
from copy import deepcopy

from kudo_staging import code, either, event, flag, msg, obj, page, setv, wait

STEP = "G1799"
OPEN = [flag("G662", False), flag("G660")]
STAIR = [76, 5, 33.5, 2]
OBJECTIVES = (
    "Approach the Council Clerk at the west edge of the orange carpet on 4F.",
    "Descend to the keep entrance. Speak to the Crane on the stone steps outside.",
)
MARKER = """    if(pid=="P104" && ::rpgvar["G660"] && !::rpgvar["G662"] && "M519" in road.dist){
        if(::rpgvar["G1799"]==1) return ["M519",22.,23.];
        if(::rpgvar["G1799"]==2) return ["M574",38.,16.75];
    }"""


def markers():
    for n,(mid,x,z) in enumerate((("M519",26.,24.),("M519",22.,23.),("M574",38.,16.75))):
        yield [mid,x,z,[["G662","==",False],["G660","==",True],[STEP,"==",n]]]


def beat(key,ms):
    return [code(f'::Rokugan.petitionBeat("{key}");'),wait(ms)]


def check(mid,e):
    sites={"M519":((16,"EP490",44,46),(17,"CE000",52,48)),"M574":((87,"EP585",76,33.5),)}
    for k,model,x,z in sites[mid]:
        site=e.get(f"#{k}#",{})
        if site.get("mdlid")!=model or site.get("pos",[])[::2]!=[x,z] or STEP not in str(site.get("page")):
            raise ValueError(f"Check petition event #{k}")


def retain(mid,fresh,previous):
    if mid not in ("M519","M574") or previous is None: return
    old=previous['event']
    keys=("#16#","#17#") if mid=="M519" else ("#87#",)
    if STEP not in str(old.get(keys[-1])): return
    check(mid,old)
    for k in keys:
        if mid=="M519":
            if any(fresh.get(k,{}).get(field)!=old[k].get(field) for field in ("mdlid","pos")):
                raise ValueError("Check Council site "+k)
        elif k in fresh:
            raise ValueError("Occupied keep stair "+k)
        fresh[k]=deepcopy(old[k])


def install(e,steps):
    hall=e["#17#"]
    clerk=e["#16#"]
    p=hall["page"][1]
    original=p["cmdblock"][0]
    c=original["cmdblocks"][0]
    if (p["trigger"]!=6 or p["reqs"]!=OPEN or original["reqs"]!=OPEN
        or len(c)!=13 or c[0]!=setv("G662") or c[-1].get("rvar")!=79
        or [b.get("name") for b in c[1:-1]]!=["","Isawa Rujo","Isawa Haruki","Isawa Rujo","Council Clerk",
                                           "Isawa Rujo","","Doji Hayato","Isawa Haruki","Doji Hayato",""]
        or clerk.get("mdlid")!="EP490" or len(clerk["page"])!=1 or clerk["page"][0]["cmdblock"]
        or "#87#" in steps or steps["#5#"].get("dest",{}).get("mapid")!="M516"):
        raise ValueError("Review Phoenix S03 and the keep entrance before staging")

    # The old automatic page played from the stairwell. Only the area before
    # Rujo starts the hearing. After he speaks, regain control at the mat.
    p["trigger"]=5
    hall["mdl"]["r"]=[0,1.,0,1.65,1.3,.89]
    p["reqs"]=[*OPEN,flag(STEP,0)]
    p["cmdblock"]=[either(p["reqs"],[
        *beat("mat",1200),c[1],*beat("sleeve",1330),c[2],*beat("reply",840),c[3],
        *beat("question",910),c[4],setv(STEP,1),obj(392),msg(OBJECTIVES[0])])]

    clerk["page"].append(page([
        *beat("register",1460),c[5],*beat("dismiss",1450),c[6],
        *beat("close",925),setv(STEP,2),obj(393),msg(OBJECTIVES[1])],[*OPEN,flag(STEP,1)]))
    clerk["page"].append(page([msg(OBJECTIVES[1])],[*OPEN,flag(STEP,2)]))
    steps["#87#"]=event(87,STAIR,[page([
        *beat("steps",1400),c[7],*beat("rice",1520),c[8],*beat("circle",860),c[9],
        *beat("listen",790),c[10],*beat("agreement",1180),c[11],c[0],setv(STEP,0),c[12]
    ],[*OPEN,flag(STEP,2)])],"EP585")


def apply(maps,gvars):
    row=dict(name="Petition to the Masters",type=2,defval=0)
    if gvars.setdefault(STEP,row)!=row: raise ValueError("Occupied "+STEP)
    hall=maps["M519"]["event"]
    stairs=maps["M574"]["event"]
    if STEP not in str(hall["#17#"]): install(hall,stairs)
    check("M519",hall)
    check("M574",stairs)
    # G662 stays false until Hayato replies. Close the council now, not on
    # returning from the garden. Keep the authored deck slots and facing.
    for n in range(11,16):
        a=hall[f"#{n}#"]
        if a.get("mdlid")!=("EP586" if n==11 else "EP564"):
            raise ValueError("Check the dais")
        req=[flag("G662",False),flag(STEP,2,"!=")]
        if a["reqs0"] not in (req[:1],req): raise ValueError("Review council schedule")
        a["reqs0"]=req
        for pg in a["page"]:
            if pg.get("reqs") not in (None,req): raise ValueError("Review council pages")
            pg["reqs"]=deepcopy(req)
