"""Phoenix S06. The book, the sea cliff, Hayato's report and the turning tide."""
from copy import deepcopy
from kudo_staging import choice, code, either, event, flag, go, msg, obj, page, setv, wait

STEP, READY, ARRIVED = "G1857", "G1858", "G1859"
OPEN = [flag("G701", False), flag("G696")]
TAG = "camellia_dawn"
OBJECTIVES = (
    "At dawn (5 to 7 am), look out to sea at the lantern east of Mieko in the coast temple town.",
    "Find Hayato on the road above the lantern in the coast temple town.",
    "Walk with Mieko from the coast temple town seawall at low tide (6 am or 6 pm).",
    "At dawn (5 to 7 am), speak to Mieko on the coast temple town seawall, west of the jetty.",
)
MARKER = """    if(pid=="P104" && ::rpgvar["G696"] && !::rpgvar["G701"] && "M297" in road.dist){
        local n=::rpgvar["G1857"];
        if(n==1 || n==2) return ["M297",43.,7.];
        if(n==3) return ["M297",43.5,9.5];
        return ["M297",41.,7.];
    }"""


def markers():
    for n,(x,z) in enumerate(((41.,7.),(43.,7.),(43.,7.),(43.5,9.5),(41.,7.))):
        yield ["M297",x,z,[["G701","==",False],["G696","==",True],[STEP,"==",n]]]


def beat(key,ms):
    return [code(f'::Rokugan.camelliaBeat("{key}");'),wait(ms)]


def guide(n):
    index={1:0,3:1,4:2}[n]
    return [setv(STEP,n),obj(394+index),msg(OBJECTIVES[index])]


def appointment(dawn,commands):
    # One copy of the dialogue and item commands, whether the player waits
    # or arrives naturally. A refusal doesn't turn the clock.
    when = "h>=5. && h<7." if dawn else "(h>=6. && h<7.5) || (h>=18. && h<19.5)"
    until = "6." if dawn else "h<6. || h>=18. ? 6. : 18."
    label = "Wait for sunrise." if dawn else "Wait for the tide to turn."
    return [code(f'local h=::Rokugan.clock.hour(); ::rpgvar["{READY}"]={when};'),
            either([flag(READY,False)],[choice(label,
                [code(f'local h=::Rokugan.clock.hour(); ::Rokugan.waitForSceneHour({until});'),setv(READY)],
                "Come back later.")]),
            either([flag(READY)],[setv(READY,False),*commands])]


def add(e,n,pos,reqs,actions,model="CE000",trigger=2):
    k=f"#{n}#"
    if k in e: raise ValueError("Occupied camellia dawn event "+k)
    s=event(n,pos,[page(actions,reqs,trigger)],model)
    s.update(memo=TAG,reqs0=deepcopy(reqs),spawndist=5)
    e[k]=s


def install(town):
    site=town["#17#"]
    p=site["page"][1]
    old=p["cmdblock"][0]
    c=old["cmdblocks"][0]
    mieko=town["#136#"]
    if (p["trigger"]!=6 or p["reqs"]!=OPEN or old["reqs"]!=OPEN
        or site["pos"][::2]!=[80,17] or mieko["pos"][::2]!=[82,14] or mieko["mdlid"]!="EP582"
        or len(c)!=29 or c[10].get("itemid")!="I177" or c[14].get("playerid")!="P133"
        or c[25].get("lvar")!="G701" or c[26].get("lvar")!="G1924" or c[-1].get("rvar")!=255
        or [m.get("name") for m in c[1:10]]!=["","Isawa Mieko","Isawa Haruki","Isawa Haruki","Isawa Mieko",
                                              "Isawa Mieko","Isawa Haruki","Isawa Mieko",""]):
        raise ValueError("Review the coast, dawn and the start of White Gravel")
    # Arrival can coincide with an unusually long first render. Give control
    # back before any movement. Keep #17's speech page at the figure itself.
    add(town,143,[80,4,17,2],[*OPEN,flag(STEP,0),flag(ARRIVED,False)],
        [c[0],setv(ARRIVED),obj(397),msg(OBJECTIVES[3])],trigger=6)
    site["pos"]=deepcopy(mieko["pos"])
    # Retire the invisible reading target after the book changes hands.
    # Otherwise its body can intercept Talk aimed at the walk page of #136.
    site["reqs0"]=[flag(STEP,0)]
    site["page"][0]["reqs"]=deepcopy(site["reqs0"])
    p["trigger"]=2
    p["reqs"]=[*OPEN,flag(STEP,0),flag(ARRIVED)]
    # Don't turn to tomorrow at 6:20 if the player arrived naturally.
    c[1]["rtKeepClock"]=True
    p["cmdblock"]=[either(p["reqs"],appointment(True,[
        *beat("blanket",1030),c[1],*beat("give",1810),c[2],
        *beat("petal",1140),c[3],*beat("turn",740),*c[4:9],*beat("close",950),
        c[10],c[11],*guide(1)]))]
    # This lookout shows the real red torii. It is a cutaway, never a
    # shortcut between the coast town and the dungeon (see marker_pass).
    lookout=[*OPEN,flag(STEP,1,">="),flag(STEP,2,"<=")]
    add(town,141,[86,4,14,2],lookout,
        appointment(True,[*beat("look",1270),setv(STEP,2),go("M302",28.,9.5)]))
    add(town,142,[87,4,19,2],[*OPEN,flag(STEP,3)],
        [*beat("report",1320),c[15],*beat("bow",1040),*guide(4)],"EP585")
    # Keep both walks, waits and stand resets from White Gravel. Haruki
    # follows a pace behind. Completion and the jetty only open at the end.
    trail=[*beat("start",1070),c[16],*c[17:19],code('::Rokugan.camelliaBeat("east");'),
           *c[19:23],code('::Rokugan.camelliaBeat("north");'),*c[23:25],
           *beat("end",420),c[25],setv(STEP,0),*c[26:]]
    mieko["page"].append(page(appointment(False,trail),[*OPEN,flag(STEP,4)]))
    return [c[9],c[12],c[13],c[14]]


def check(mid,e):
    sites={"M297":((17,"CE000",82,14),(136,"EP582",82,14),(141,"CE000",86,14),(142,"EP585",87,19),(143,"CE000",80,17)),
           "M302":((78,"CE000",56,19),)}
    for n,model,x,z in sites[mid]:
        a=e.get(f"#{n}#",{})
        if a.get("mdlid")!=model or a.get("pos",[])[::2]!=[x,z] or STEP not in str(a.get("page")):
            raise ValueError(f"Review {mid} #{n} dawn scene")


def retain(mid,fresh,previous):
    if not previous or mid not in ("M297","M302"): return
    old=previous["event"]
    if old.get("#141#" if mid=="M297" else "#78#",{}).get("memo")!=TAG: return
    check(mid,old)
    for n in ((17,136,137,138,139,140,141,142,143) if mid=="M297" else (78,)):
        k=f"#{n}#"
        if n==17:
            if fresh[k]["mdlid"]!=old[k]["mdlid"] or "G696" not in str(fresh[k]):
                raise ValueError("Check coast return site")
        elif k in fresh: raise ValueError("Occupied "+mid+" "+k)
        fresh[k]=deepcopy(old[k])


def apply(maps,gvars):
    for k,row in ((STEP,dict(type=2,name="Howl at dawn",defval=0)),
                  (READY,dict(type=1,name="Howl at dawn: light or tide",defval=False)),
                  (ARRIVED,dict(type=1,name="Howl at dawn: ashore",defval=False))):
        if gvars.setdefault(k,row)!=row: raise ValueError("Occupied "+k)
    town=maps["M297"]["event"]
    cliff=maps["M302"]["event"]
    # The temple hireling stands by the prayer rack instead of between
    # Mieko and the road. Keep the paid follower and all other posts intact.
    priest=town["#18#"]
    if (priest.get("mdlid")!="EP486" or priest["pos"] not in ([96,4,21,2],[98,4,24,2])
        or not any(r.get("lvar")=="G293" and r.get("rvar")==36 and r.get("op")=="!="
                   for r in priest.get("reqs0") or [])):
        raise ValueError("Review M297 Sea-shrine Priestess")
    priest["pos"]=[98,4,24,2]
    # A touch page wins over a talk page. Keep the sailor's touch area
    # on his side of the jetty so a Check toward #137 only speaks to Mieko.
    # The same priority applies at the shrine behind #140. Keep a broad
    # front for the altar without extending it down onto Mieko's step.
    for k,pos,match,x,z in (("#15#",[108,12],"G699",.16,.60),
                            ("#7#",[93,25],"cleanseTaint",.70,.40)):
        site=town[k]
        volume=site.get("mdl",{}).get("r")
        target=[0,1.,0,x,1.,z]
        if (site["pos"][::2]!=pos or site["mdlid"]!="CE000" or match not in str(site)
            or volume not in ([0,1.,0,1.,1.,1.],target)):
            raise ValueError("Review M297 approach "+k)
        site["mdl"]["r"]=target
    scene=None
    if STEP not in str(town["#17#"]): scene=install(town)
    if "#78#" not in cliff:
        if scene is None:
            from gen_maps import S06_PHX4
            scene=deepcopy([S06_PHX4[i] for i in (8,11,12,13)])
        if not scene[0].get("text","").startswith("At the red torii,") or scene[-1].get("playerid")!="P133":
            raise ValueError("Check cliff return")
        add(cliff,78,[56,4,19,2],[*OPEN,flag(STEP,2)],[
            wait(590),*beat("wolves",8910),*scene,*guide(3),go("M297",43.,8.)],trigger=6)
    check("M297",town)
    check("M302",cliff)
