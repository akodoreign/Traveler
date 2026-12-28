"""Night at the lake inn and the second climb. Keep X014 a separate full night."""
from copy import deepcopy
from kudo_staging import choice, code, either, event, flag, obj, page, setv, wait

STEP="G1938"
TAG="mitsuhide_night"
STAY=[flag("G624"),flag("G627",False),flag("G1730",False)]
ENTRY=[flag("G617"),*STAY]
CLIMB=[flag("G627"),flag("G628",False),flag("G641",False),flag("G1730",False)]
OBJECTIVES=(
    "Lie down on the east futon at the lake inn. Wait there until 8 pm or come back at night.",
    "Step outside the lake inn. Look east along the mountain road from the lantern by the inn door.",
)


def beat(name,duration):
    return [code(f'::Rokugan.ridgeBeat("{name}");'),wait(duration)]


def watch(index,pos,reqs,at,trigger,label,body):
    # Visiting in daylight never forces time forward. If the player returns
    # after dawn, leave a check prompt instead of looping a proximity trigger.
    active=[*reqs,flag(STEP,at,"<=" if trigger==5 else "==")]
    retry=[*reqs,flag(STEP,at+1)]
    act=[code("W = ::Rokugan.ridgeLate();"),
         either([flag("W",False)],[choice("Wait until 8 pm.",[
             code("::Rokugan.waitForSceneHour(20.); W = true;")],
             "Come back later.",[setv(STEP,at+1 if trigger==5 else at)])]),
         either([flag("W")],body)]
    if trigger==1:
        p=page([either(deepcopy(active),act)],active,1)
        p["searchtext"]=label
        e=event(index,pos,[page([],None,0),p])
        e.update(memo=TAG,spawndist=5)
        return e
    p=page([either(deepcopy(retry),deepcopy(act))],retry,1)
    p["searchtext"]=label
    e=event(index,pos,[page([],None,0),page([either(deepcopy(active),act)],active,trigger),p])
    e.update(memo=TAG,spawndist=5)
    return e


def install(events,index,record):
    key=f"#{index}#"
    if key in events and events[key]!=record:
        raise ValueError("Check ridge event "+key)
    events[key]=record


def apply(maps,gvars):
    state=dict(type=2,name="Mitsuhide: room, street or pass",defval=0)
    if gvars.setdefault(STEP,state)!=state:raise ValueError("Check "+STEP)
    room=maps["M935"]["event"]
    req=[*ENTRY,flag(STEP,2,"<")]
    bed=[*beat("lay",1060),*beat("rest",1770),code("::Rokugan.ridgeEvening();"),
         *beat("rise",1240),setv(STEP,2),obj(428)]
    select=[setv(STEP,1),obj(427),code("W = ::Rokugan.ridgeLate();"),
            either([flag("W")],[choice("Lie down for a while.",deepcopy(bed),"Leave.")],
                [choice("Rest until 8 pm.",bed,"Come back later.")])]
    p=page([either(deepcopy(req),select)],req,1)
    p["searchtext"]="Use the east futon"
    rest=event(7,[23.5,2,18.4,2],[page([],None,0),p])
    rest.update(memo=TAG,spawndist=5)
    install(room,7,rest)

    climb=watch(9,[16,4,20,1],CLIMB,4,5,"Watch the mountain path",[
        *beat("ridge",4750),*beat("follow",850),setv(STEP,6)])
    climb["mdl"]["r"]=[0,1.,0,1.44,1.,3.27]
    install(maps["M795"]["event"],9,climb)

    city=maps["M285"]["event"]
    p=city["#12#"]["page"][3]
    if p.get("memo")==TAG:
        if city["#206#"].get("memo")!=TAG:raise ValueError("Restore the night watch")
        return
    c=deepcopy(p["cmdblock"])
    if len(c)==10:
        # The global optional-save pass follows stage_quests on a fresh map.
        c.insert(6,code('::rpgvar["G1398"] = 1075;'))
        c.insert(8,code('::rpgvar["G1398"] = 0;'))
    if (p["reqs"]!=STAY or flag("G617") not in city["#12#"]["reqs0"] or len(c)!=12 or c[5]!=setv("G627") or
            c[6]!=code('::rpgvar["G1398"] = 1075;') or c[7].get("text0")!="Rest and save." or
            c[8]!=code('::rpgvar["G1398"] = 0;') or c[10].get("rvar")!=75 or
            "fewer, brighter" not in c[0]["text"]):
        raise ValueError("Review the second watch at the guest houses")
    p["cmdblock"]=[either(ENTRY,[either([flag(STEP,2,"<")],[
        choice("Take the east futon at the lake inn.",
               [setv(STEP,1),obj(427)],"Come back later.")],
        [choice("Look for the lantern by the inn door.",[obj(428)],"Leave.")])])]
    p["memo"]=TAG
    street=watch(206,[91,4,23,2],ENTRY,2,1,"Look up the mountain road",[
        *beat("turn",1040),*beat("street",3190),c[0],*beat("door",940),
        c[5],setv(STEP,4),*c[6:11]])
    street["mdl"]["r"]=[0,1.,0,.88,1.,.73]
    install(city,206,street)


def marker():
    # marker_pass concatenates page conditions and the explicit run-time guard.
    req=[["G617","==",True],["G624","==",True],["G1730","==",False],[STEP,"==",2]]
    return ["M285",45.5,11.5,[["G627","==",False],*req,*req]]
