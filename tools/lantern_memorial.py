"""Close the memorial at the water, then visit the envoys and the Council by daylight."""
from copy import deepcopy
from kudo_staging import actor, choice, code, either, event, flag, go, obj, page, setv, wait

STEP="G1948"
DUE="G1949"
TAG="lantern_memorial"
OBJECTIVES=(
    "Set a lantern afloat for Hoju at the lakeshore south of the inn. Come after 8 pm or wait there.",
    "Return to the inn's north door at 8 am. You can wait there or sleep at the inn.",
    "Look in both rooms in the envoys' wing, then see Mieko near the cedar doors.",
    "Find Asako Keiki on the lakeside road, west of the inn.",
    "See Ashimita and Kamasari off by the guard on the road to Kyuden Isawa.",
)
ROUTE=[flag("G628"),flag("G630",False),flag("G1730",False)]
OPEN=[*ROUTE,flag(STEP,2,">="),flag(STEP,6,"<=")]
HALL=[*ROUTE,flag(STEP,3,">="),flag(STEP,7,"<=")]
ASSEMBLY=[*ROUTE,flag(STEP,1)]
AUDIENCE=[*ROUTE,flag(STEP,7)]
DEPART=[*ROUTE,flag(STEP,8)]


def beat(key,delay):
    return [code(f'::Rokugan.memorialBeat("{key}");'),wait(delay)]


def guard(conditions,cmd,label="",trigger=1):
    p=page([either(deepcopy(conditions),cmd)],deepcopy(conditions),trigger)
    p.update(memo=TAG,searchtext=label)
    return p


def role(n,model,x,y,z,req):
    a=actor(n,[x,y,z,2],model,deepcopy(req))
    a.update(memo=TAG,spawndist=5,reqs0=deepcopy(req))
    return a


def desk():
    # G1949 is an absolute hour. Both an ordinary overnight stay and a
    # longer absence satisfy it, even after returning from a different map.
    enter=[code("W = ::Rokugan.memorialMorning();"),
           either([flag("W",False)],[choice("Wait until 8 am.",[
               code("::Rokugan.untilMemorialMorning(); W = true;")],"Come back later.")]),
           either([flag("W")],[either([flag(STEP,2)],[setv(STEP,3),obj(434)]),
                                go("M628",11.,5.)])]
    return guard(OPEN,enter,"The envoys' wing")


def testimony(t,cue):
    # Studying a bed never solves a clue in the later evidence case.
    for n,x,other,first,key,name,ep in (
        (196,12.,5,4,"west","Ikoma Hidenori","EP1300"),
        (197,32.,4,5,"east","Otomo Yasutsune","EP583"),
    ):
        b=role(n,ep,x,2,23.6,HALL)
        b["page"]=[page([],None,0),guard([*HALL,flag(STEP,7,"<")],[*beat(key,2080),
            either([flag(STEP,3)],[setv(STEP,first)],
                   [either([flag(STEP,other)],[setv(STEP,6)])])],name,2)]
        t[f"#{n}#"]=b
    a=role(198,"EP582",22.,2,13.6,HALL)
    a["page"]=[page([],None,0),guard([*ROUTE,flag(STEP,6)],
        [*beat("council",1890),*beat("appeal",1440),dict(cue,rtKeepClock=True),
         setv(STEP,7),obj(435)],"Isawa Mieko",2)]
    t["#198#"]=a
    t["#199#"]=role(199,"EP490",19.7,2,14.2,HALL)
    t["#200#"]=role(200,"EP504",24.3,2,14.2,HALL)


def stage(t,rooms):
    old=t["#5#"]["page"][1]
    c=deepcopy(old["cmdblock"][0]["cmdblocks"][0])
    expected=[flag("G642",False),flag("G628")]
    leave=next(i for i,a in enumerate(c) if a["cmd"]=="cmd_memberop")
    if (old["reqs"]!=expected or c[0]!=setv("G642") or c[5].get("itemid")!="I172"
        or c[leave].get("playerid")!="P131" or c[leave]["slot"] is not None
        or c[leave+2]!=setv("G630") or c[3].get("name")!="Asako Keiki"
        or c[4].get("name")!="Isawa Haruki" or not c[2].get("text","").startswith("By morning")
        or t["#6#"]["reqs0"]!=[flag("G628",False)] or t["#14#"]["mdlid"]!="EP580"):
        raise ValueError("Review the memorial, gift and farewell")
    if any(t.get(f"#{i}#") for i in range(207,213)) or any(
        rooms.get(f"#{i}#",{}).get("memo",TAG)!=TAG for i in range(196,201)):
        raise ValueError("Occupied lantern procession slot")
    kama=t["#16#"]
    if kama["mdlid"]!="EP557" or kama.get("reqs0"):
        raise ValueError("Review Kamasari's place before his departure")
    kama["reqs0"]=[flag("G630",False),flag(STEP,8,"<")]
    testimony(rooms,c[2])
    begin=[setv(STEP,1),obj(432)]
    farewell=[c[leave],setv(STEP,8),obj(436)]
    # Original arrivals commit G642 before the opening line. An old save
    # with Courage or the scroll already awarded must skip the gift itself.
    recovery=[code('W = ::rpgvar["G638"] || ::rpgstat.countItems("I172",false)>0;'),
        either([flag("W")],[setv("G638"),*deepcopy(farewell)],deepcopy(begin))]
    starter=t["#5#"]
    # Camera distance is unsuitable for a recovery trigger. An interrupted
    # arrival may have been saved beside the far gate, beyond view of the pier.
    starter.update(memo=TAG,spawndist=5)
    starter["page"][1:]=[
        guard([*expected,flag("G630",False),flag("G1730",False),flag(STEP,0)],[c[0],*begin],"",6),
        guard([*ROUTE,flag("G642"),flag(STEP,0)],recovery,"",6)]
    for p in t["#7#"]["page"][1:]:
        p["reqs"].append(flag("G628",False))
        p["cmdblock"]=[either(deepcopy(p["reqs"]),p["cmdblock"],deepcopy(t["#7#"]["page"][0]["cmdblock"]))]
    ceremony=[code("W = ::Rokugan.ridgeLate();"),
        either([flag("W",False)],[choice("Wait until 8 pm.",[
            code("::Rokugan.ridgeEvening(); W = true;")],"Come back later.")]),
        either([flag("W")],[
            *beat("shore",1710),*beat("offer",2640),*beat("drift",2770),dict(c[1],rtKeepClock=True),
            *beat("garden",4230),code("::Rokugan.markMemorialMorning();"),
            setv(STEP,2),obj(433)])]
    lantern=event(207,[80.9,4,14,2],[page([],None,0),guard(ASSEMBLY,ceremony,"Hoju's lantern")])
    lantern.update(memo=TAG,spawndist=5)
    t["#207#"]=lantern
    t["#208#"]=role(208,"EP1300",83.82,4,18.4,ASSEMBLY)
    t["#209#"]=role(209,"EP583",85.6,4,19.4,ASSEMBLY)
    t["#210#"]=role(210,"EP582",87.34,4,20.3,ASSEMBLY)
    # Keep the physical I172 and the original skill and Rank 2 flags together.
    # An interrupted item operation can be tried again at the same actor.
    gift=[*beat("question",1400),c[3],*beat("calendar",1300),c[4],
          *beat("gift",1850),code('W = ::rpgstat.countItems("I172",false)==0;'),
          either([flag("W")],[c[5]]),code('W = ::rpgstat.countItems("I172",false)>0;'),
          either([flag("W")],[*c[6:leave],*farewell])]
    t["#15#"]["page"].append(guard(AUDIENCE,gift,"Asako Keiki",2))
    t["#211#"]=role(211,"EP557",37.1,4,46.2,DEPART)
    a=role(212,"EP318",39.5,4,46.,DEPART)
    a["page"]=[guard(DEPART,[*beat("part",1220),c[leave+1],*beat("road",2830),
              setv(STEP,9),*c[leave+2:]],"Shiba Ashimita",2)]
    t["#212#"]=a


def apply(maps,gvars):
    for key,name in ((STEP,"The closing lanterns at Honored Treaty City"),(DUE,"Morning following the lanterns (absolute hour)")):
        reg=dict(type=2,name=name,defval=0)
        if gvars.setdefault(key,reg)!=reg:raise ValueError("Review "+key)
    t=maps["M285"]["event"]
    h=maps["M628"]["event"]
    door=maps["M935"]["event"]["#4#"]
    if door.get("memo")!="envoy_house":raise ValueError("Review the inn's north door")
    if len(door["page"])==2:door["page"].append(desk())
    if len(door["page"])!=3 or door["page"][2]!=desk():raise ValueError("Review the memorial door")
    if t["#5#"].get("memo")!=TAG:
        stage(t,h)
    elif (any(t.get(f"#{n}#",{}).get("memo")!=TAG for n in range(207,213)) or
          any(h.get(f"#{n}#",{}).get("memo")!=TAG for n in range(196,201)) or
          t["#15#"]["page"][-1].get("memo")!=TAG):
        raise ValueError("Incomplete memorial sequence")
