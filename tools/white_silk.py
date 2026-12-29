"""Sanae burns a blank scroll in public. The real copy is accounted for in private."""
from copy import deepcopy
from crane_camp import access, CLEAR
from kudo_staging import code, either, event, flag, msg, page, setv, wait

TASK="G1635"
DESC={"type":2,"defval":0,"name":"Crane court (1 brazier, 2 corridor, 3 sword stand)"}
SITES={110:([49.,10,48.5,0],"EP305"),
       111:([62.,10,39.,1],"EP305"),
       112:([70.5,10,48.5,0],"CE000")}
FUTURE=[flag(v,False) for v in ("G434","G1235","G1207")]
OPEN=[flag("G439",False),flag("G430"),flag("G432",False),flag(TASK,0),*FUTURE]
PENDING=[flag("G430"),flag("G439"),flag("G432"),*FUTURE]
GUIDE=["Join Sanae at the brazier.","Meet Sanae alone by the east screen.",
       "Go around the east screen to Rensei's sword stand."]
BRING="Bring Rensei back to finish his visit at court."


def beat(k,t=0):
    return [code(f'::Rokugan.courtSilk("{k}");')]+([wait(t)] if t else [])


def normalize(c):
    """Use the shipped custody condition and performances on freshly built maps."""
    if c[1].get("text")=="One question, Rensei-san. The House's honor, or the Empire?":
        c[1]["text"]=("One question, Rensei-san. Your father wanted that play burned, for the House's "
                      "honor. It may be the only thing that can finish her, for the Empire. Which?")
    if c[1].get("name")=="Doji Sanae":
        c.insert(1,msg("After the duel. Lady Doji Sanae receives Kakita Rensei in her rooms, the court's "
                       "murmur still loud beyond the screens."))
    if c[7].get("text")=="Later, alone, she slides the real one out of her sleeve and into Kakita Rensei's hands.":
        c[7]=either([flag("G429")],[
            msg("Later, alone, she slides the true copy out of her sleeve and into Kakita Rensei's hands.")],[
            msg("Later, alone, she finds Rensei in the corridor. His sleeve is still heavy with his own copy.")])
        c[7]["rtfx"]="3b40c4be2218"
    if c[10].get("text")=="Why help me?":c[10].update(emo="surprised",act="think")
    if c[13].get("text")=="...Father.":c[13].update(emo="sad",zoom=True)
    if c[-4].get("text","").startswith("A play about a demon, banned for four hundred years."):
        c[-4]["text"]=("A play about a demon, banned for four hundred years. Rensei rehearsed it in secret, "
                       "performed it at the Empress herself, faced his father on the white sand - and found "
                       "a new hilt-wrap on his sword with no note at all.")


def stage(maps,variables):
    if TASK in variables and variables[TASK]!=DESC:raise ValueError("Check G1635 in the Crane court")
    variables[TASK]=dict(DESC)
    if "M509" not in maps:return
    r=maps["M509"]["event"]
    p=r["#16#"]["page"][1]
    cond,=p["cmdblock"]
    c,=cond["cmdblocks"]
    if any(f"#{i}#" in r for i in SITES):
        for n,(pos,model) in SITES.items():
            e=r.get(f"#{n}#",{})
            if (e.get("name")!=f"*custom-{n}" or e.get("pos")!=pos or e.get("mdlid")!=model
                    or e.get("reqs0")!=[flag(TASK,n-109),*PENDING]):
                raise ValueError(f"Check M509 #{n} before moving the court")
        if cond["reqs"]!=OPEN or beat("ask")[0] not in c:
            raise ValueError("Check Sanae's original question")
        return
    normalize(c)
    if (c[0]!=setv("G439") or c[3]["cmd"]!="cmd_choices" or c[4]!=setv("G432")
            or c[7].get("reqs")!=[flag("G429")] or c[14]["reqs"][0]["lvar"]!="NUM_I147"
            or c[15].get("itemid")!="A126" or c[17]!=setv("G434")
            or c[-2].get("lvar")!="G1227" or c[-1]!=setv("G1230")):
        raise ValueError("Check scroll custody and the final directions")
    # Four fixed courtiers leave with the public audience. The old story
    # continues to show them on earlier returns, before the decision.
    for n in range(12,16):
        a=r[f"#{n}#"]
        if a.get("mdlid")!="EP494" or a.get("reqs0")!=[flag("G434",False)]:
            raise ValueError(f"Check witness #{n}")
        tests=[flag("G434",False),flag(TASK,2,"<")]
        a["reqs0"]=deepcopy(tests)
        a["page"][0]["reqs"]=tests
    def add(n,cmd):
        pos,model=SITES[n]
        req=[flag(TASK,n-109),*PENDING]
        o=event(n,list(pos),[page([*access(BRING),*cmd],deepcopy(req),1)],model)
        o["spawndist"]=5
        o["reqs0"]=deepcopy(req)
        r[f"#{n}#"]=o
    add(110,[*beat("gather",670),*beat("flame",1640),c[5],*beat("ash",560),c[6],
             *beat("depart",1630),*beat("release"),CLEAR,setv(TASK,2),msg(GUIDE[1]),CLEAR])
    add(111,[*beat("sleeve",1535),c[7],c[8],*beat("reply",510),c[9],
             *beat("why",470),c[10],*beat("finish",565),c[11],*beat("release"),c[14],
             CLEAR,setv(TASK,3),msg(GUIDE[2]),CLEAR])
    # The world clock reads the original night cue. Neither the generic
    # fallback objective nor the unsigned letter opens before the last gift.
    add(112,[*beat("stand",610),c[12],*beat("bind",1510),*beat("father",665),c[13],
             *beat("release"),c[15],c[16],CLEAR,c[17],setv(TASK,0),*c[18:]])
    p["reqs"]=[*deepcopy(OPEN),flag("G1321")]
    cond["reqs"]=deepcopy(OPEN)
    c[:]=[*access(),c[0],*beat("screens",850),c[1],*beat("ask",590),c[2],c[3],
          *beat("release"),c[4],setv(TASK,1),msg(GUIDE[0]),CLEAR]


def original(r):
    """Keep the original order for cue and signpost regression checks."""
    e=deepcopy(r["#16#"])
    def keep(block):
        return [deepcopy(c) for c in block[2:] if not (
            c.get("cmd")=="cmd_wait" or c.get("code","").startswith("::Rokugan.courtSilk(")
            or c==CLEAR or c.get("lvar")==TASK or c.get("text") in GUIDE)]
    p=e["page"][1]
    c=p["cmdblock"][0]["cmdblocks"][0]
    public,copy,end=(keep(r[f"#{n}#"]["page"][0]["cmdblock"]) for n in SITES)
    c[:]=keep(c)+public+copy[:-1]+end[:2]+[copy[-1]]+end[2:]
    p["reqs"]=deepcopy(OPEN[:2])
    p["cmdblock"][0]["reqs"]=deepcopy(OPEN[:2])
    return e


def markers(n):
    pos=SITES[n][0] if n!=16 else [52,10,48]
    req=[flag(TASK,n-109),*PENDING] if n!=16 else OPEN
    return ["M509",pos[0]*.5,pos[2]*.5,[[t["lvar"],t["op"],t["rvar"]] for t in req]]
