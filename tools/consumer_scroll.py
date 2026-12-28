"""Confront Hioninmaru at night, retrieve Sadahisa's scroll and choose where it goes."""
from copy import deepcopy
from kudo_staging import actor, choice, code, either, event, flag, obj, page, setv, wait

TAG="consumer_scroll"
STEP="G1939"
OBJECTIVES=(
    "Check the scroll in the snow beside Hioninmaru, south of Mitsuhide's torii.",
    "Take the scroll west to Asako Keiki. She is waiting with the Council's strongbox.",
    "Return to the lake for the memorial. Check the lantern west of the torii or descend the mountain path.",
)
ACTIVE=[flag("G627"),flag("G628",False)]
FIGHT=[flag("G641",False),*ACTIVE,flag(STEP,1,"<=")]
VICTORY=[*ACTIVE,flag("G641")]
LOOT=[*VICTORY,flag(STEP,2)]
COUNCIL=[*VICTORY,flag(STEP,3)]
HOME=[flag("G627"),flag("G628"),flag("G642",False),flag("G630",False),flag(STEP,4)]
INTERRUPTED=[*VICTORY,flag(STEP,0),flag("G642",False),flag("G630",False),flag("G1730",False)]


def beat(k,ms):
    return [code(f'::Rokugan.consumerBeat("{k}");'),wait(ms)]


def touch(req,body,label,trigger=1):
    p=page([either(deepcopy(req),body)],req,trigger)
    p["searchtext"]=label
    return p


def spot(n,x,z,req,body,label,width=.66,depth=.64):
    e=event(n,[x,4,z,2],[page([],None,0),touch(req,body,label)])
    e.update(memo=TAG,spawndist=5)
    e["mdl"]["r"]=[0,1.,0,width,1.,depth]
    return e


def apply(maps,gvars):
    reg=dict(type=2,name="Consumer: challenge, retrieve, seal or return",defval=0)
    if gvars.setdefault(STEP,reg)!=reg:raise ValueError("Check "+STEP)
    t=maps["M287"]["event"]
    extra=("#87#","#88#","#89#","#90#","#91#")
    if t["#9#"].get("memo")==TAG:
        if any(t.get(key,{}).get("memo")!=TAG for key in extra):raise ValueError("Partial Consumer scene")
        return
    if any(k in t for k in extra):raise ValueError("Check the west side of Mitsuhide's torii")
    scene=t["#9#"]["page"][0]["cmdblock"][0]
    c=deepcopy(scene["cmdblocks"][0])
    if (scene["reqs"]!=FIGHT[:2] or len(c)!=18 or c[0]!=setv("G641") or
        c[7].get("gid")!=81 or c[7].get("losefunc")!=0 or
        c[11].get("text0")!="Give it to the Council." or c[12]!=setv("G628") or
        c[-1].get("dest",{}).get("mapid")!="M285"):
        raise ValueError("Review Hioninmaru's challenge")
    for n in (6,7,8):
        e=t[f"#{n}#"]
        if e.get("mdlid")!=("EP424" if n==6 else "EP420") or e["reqs0"]!=ACTIVE:
            raise ValueError("Check the painted cultists")
        e.update(spawndist=5,memo=TAG)
        e["reqs0"]=ACTIVE+[flag(STEP,3,"<") if n==6 else flag("G641",False)]
    t["#6#"]["pos"]=[56,4,17,2]
    t["#7#"]["pos"]=[52,4,14.3,2]
    t["#8#"]["pos"]=[60,4,14.3,2]
    # The group in battle 81 has three painted cultists, just two carrying torches.
    t["#91#"]=deepcopy(t["#7#"])
    t["#91#"].update(name="*custom-91",pos=[60.15,4,18.3,2])
    # G641 used to be set before the fight. A new attempt never enters
    # the recovery path, even if the engine returns to the approach.
    assault=[setv(STEP,1),*beat("show",1540),dict(c[1],rtKeepClock=True),
             *beat("boast",1290),c[2],*beat("read",940),c[3],
             *beat("warn",1150),c[4],c[5],*beat("circle",1040),c[6],
             code("::Rokugan.endConsumer();"),c[7],
             setv(STEP,2),c[0],*beat("fall",1830),c[8],*beat("answer",1150),c[9],
             *beat("drop",1430),c[10],obj(429)]
    challenge=[code("W = ::Rokugan.ridgeLate();"),
               either([flag("W",False)],[choice("Wait until 8 pm.",[
                    code("::Rokugan.ridgeEvening(); W = true;")],"Come back later.")]),
               either([flag("W")],assault)]
    t["#9#"]=spot(9,56,16,FIGHT,challenge,"Confront Hioninmaru",1.18,.98)

    close=[c[12],setv(STEP,4),obj(431)]
    choice_cmd=c[11]
    council,keep=choice_cmd["cmdblocks"]
    if (len(council)!=1 or len(keep)!=3 or keep[0]!=setv("G629") or keep[1].get("itemid")!="I169"):
        raise ValueError("Review the two scroll choices")
    choice_cmd["cmdblocks"]=[
        [*beat("look",1170),setv(STEP,3),obj(430)],
        [*beat("keep",1130),code('W = ::rpgstat.countItems("I169",false)==0;'),
         either([flag("W")],[keep[1]]),code('W = ::rpgstat.countItems("I169",false)>0;'),
         either([flag("W")],[keep[0],keep[2],*deepcopy(close)])]]
    t["#87#"]=spot(87,56,15.6,LOOT,[*beat("take",2210),choice_cmd],"Recover the scroll",1.04,.94)
    e=actor(88,[48,4,14.5,2],"EP580",COUNCIL)
    e.update(reqs0=COUNCIL,spawndist=5,memo=TAG)
    e["page"]=[touch(COUNCIL,[*beat("give",1890),*beat("hide",1430),
        *beat("lock",2070),council[0],*deepcopy(close)],"Asako Keiki",2)]
    t["#88#"]=e
    t["#89#"]=spot(89,44,17,HOME,deepcopy(c[13:]),"Return to the lake")
    # The previous page offered no save between the battle and the choice.
    # A stranded legacy scene has no victory counter. Never refight it or
    # issue another copy when the prior choice or the actual item survived.
    recover=[code('W = ::rpgvar["G629"] || ::rpgstat.countItems("I169",false)>0;'),
             either([flag("W")],[setv("G629"),*deepcopy(close)],[setv(STEP,2),obj(429)])]
    e=event(90,[42,4,17,2],[page([],None,0),touch(INTERRUPTED,recover,"",6)])
    e.update(memo=TAG,spawndist=5)
    t["#90#"]=e


def marker():
    # W is the answer to a local wait prompt, not a saved prerequisite.
    return ["M287",28.,8.,[["G641","==",False],["G627","==",True],
                            ["G628","==",False],[STEP,"<=",1]],"opener"]
