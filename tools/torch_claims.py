"""Mitsuhide's torii. Carry the original three claims between their witnesses."""
from copy import deepcopy

from kudo_staging import actor, code, either, flag, obj, page, setv, wait

STEP="G1937"
MEMO="torii_crowd"
OBJECTIVES=(
    "Answer the first claim. Speak to the young torchbearer on the west side of Mitsuhide's torii.",
    "Answer the second claim. Speak to the envoy on the east side of the torii.",
    "Answer the final claim. Speak to the mob leader in the middle of the crowd.",
    "Stand at Mitsuhide's torii, between the stone lanterns. Check the gate to face the crowd.",
)
ACTIVE=[flag("G622"),flag("G624",False)]
CLAIMANTS=(3,84,2)


def beat(k,ms):
    return [code(f'::Rokugan.toriiBeat("{k}");'),wait(ms)]


def phase(i):
    return [setv(STEP,i),obj(422+i)]


def apply(maps,gvars):
    reg=dict(type=2,name="Mitsuhide's torii: claim (1-3), verdict (4)",defval=0)
    if gvars.setdefault(STEP,reg)!=reg:
        raise ValueError("Used "+STEP)
    t=maps["M287"]["event"]
    if t["#5#"].get("memo")==MEMO:
        for k in (2,3,10,84,85,86):
            if t[f"#{k}#"].get("memo")!=MEMO:raise ValueError("Partial debate")
        return
    if any(f"#{i}#" in t for i in (84,85,86)):
        raise ValueError("Check M287 torchbearers")
    opening=t["#5#"]["page"][0]["cmdblock"]
    branch=opening[0]
    c=branch["cmdblocks"][0]
    if (len(c)!=17 or c[0]!=setv("G640") or c[5]!=setv("G626",0) or
            c[14]!=setv("G624") or c[-1].get("rvar")!=77 or
            [t[f"#{k}#"]["mdlid"] for k in (2,3,4)]!=["EP584","EP463","EP463"] or
            any(c[j]["cmd"]!="cmd_choices" for j in (7,9,11)) or
            len(t["#10#"]["page"])!=3 or branch["reqs"]!=[flag("G640",False),flag("G622")]):
        raise ValueError("Review M287 debate")
    branch["cmdblocks"][0]=[c[0],either([flag("G624",False)],[
        *beat("approach",1260),c[1],*beat("shout",1220),c[2],*beat("shield",1680),c[3],
        c[4],c[5],*phase(1)])]
    t["#5#"]["memo"]=MEMO
    # A pre-staging interruption could leave the opener spent but the debate
    # unresolved. Only an already awarded gate can bypass the claims.
    opening.append(either([*ACTIVE,flag("G640"),flag(STEP,0)],[
        either([flag("G625")],phase(4),[deepcopy(c[5]),*phase(1)])]))
    for key,who,x,z in ((84,"EP494",63,15),(85,"EP1160",49,14),(86,"EP340",57,10)):
        a=actor(key,[x,4,z,0],who,deepcopy(ACTIVE))
        a.update(reqs0=deepcopy(ACTIVE),memo=MEMO,spawndist=5)
        t[f"#{key}#"]=a
    for i,n in enumerate(CLAIMANTS,1):
        a=t[f"#{n}#"]
        a.update(memo=MEMO,spawndist=5)
        req=[*ACTIVE,flag(STEP,i)]
        v=c[5+2*i]
        for answer,block in enumerate(v["cmdblocks"]):
            strong=any(b.get("lvar")=="G626" for b in block)
            key="ashimita" if i==2 and answer==1 else "reply"+str(i)
            block[:]=[*beat(key,1130),*block[:-1],*beat("look" if strong else "defy",940),block[-1]]
        p=page([either(deepcopy(req),[
            *beat("claim"+str(i),1030),c[4+2*i],v,*phase(i+1)])],req,2)
        p["searchtext"]=("Answer the torchbearer","Answer the envoy","Answer the mob leader")[i-1]
        a["page"].append(p)
    decision=c[13]
    keep,lose=decision["cmdblocks"]
    if decision["reqs"]!=[flag("G626",2,">=")] or keep[0]!=setv("G625") or len(lose)!=1:
        raise ValueError("Review the verdict")
    keep[:]=[*beat("spare",1180),keep[1],*beat("withdraw",2760),keep[0],*keep[2:]]
    lose[:]=[*beat("hurl",1510),*beat("burn",3520),*beat("smoke",2570),lose[0]]
    verdict=[*ACTIVE,flag(STEP,4)]
    p=page([either(deepcopy(verdict),[
        either([flag("G625",False)],[*beat("front",1370),*beat("lower",2190),c[12],decision]),
        c[14],setv(STEP,0),*c[15:]])],verdict,1)
    p["searchtext"]="Face the crowd"
    t["#10#"]["page"].append(p)
    t["#10#"]["memo"]=MEMO


def marker():
    # Both outcomes complete G624. The first true flag in the nested decision
    # is G625, which belongs exclusively to the successful argument.
    return ["M287",28.,10.5,[["G624","==",False],["G622","==",True],[STEP,"==",4]],"opener"]
