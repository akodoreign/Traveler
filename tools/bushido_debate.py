"""Beat 3 of Winter Court. Keep the installed words, choices and prize intact."""
from copy import deepcopy
from kudo_staging import choice,code,either,event,flag,msg,obj,page,setv,wait

STEP="G1796"
DUE="G1797"
ACTIVE=[flag("G497"),flag("G498",False)]
FREE=[flag("G509",False),flag("G1349",False)]
HALL={117:("EP574",[48,10,44,2]),118:("EP578",[50,11,54,2]),119:("EP567",[54,10,47,2])}
YARD={10:("EP567",[78,4,28,2]),11:("EP568",[78,4,28,2])}
OBJECTIVES=(
    "Answer the Matsu speaker on the carpet in the 1F hall, 8 am to 6 pm.",
    "See the karo beside Toturi on the north dais, 1F, 8 am to 6 pm.",
    "Visit Kafu in the courtyard garden at 8 am two mornings later. You can wait with him.",
    "Ask Kafu about his sword just south of the lion crest in the courtyard garden.",
)


def beat(key,duration):
    return [code(f'::Rokugan.debateBeat("{key}");'),wait(duration)]


def attend(action):
    return [code('local h=::Rokugan.clock.hour(); W=h>=8. && h<18.;'),
            either([flag("W",False)],[choice("Wait for court at 8 am.",
                [code("::Rokugan.waitForSceneHour(8.); W=true;")],"Come back later.")]),
            either([flag("W")],action),wait(325)]


def meet():
    # A second visit can be tomorrow or only one minute before Kafu arrives.
    # Repeat the same relative day as the Journal, not the original countdown.
    place="Meet Kafu in the courtyard garden from 8 am "
    return [code('W=int(::rpgvar["G1797"]/24)>1+::Rokugan.clock.day();'),
            either([flag("W")],[msg(place+"in two mornings.")],[
                code('W=int(::rpgvar["G1797"]/24)>::Rokugan.clock.day();'),
                either([flag("W")],[msg(place+"tomorrow.")],[msg(place+"today.")])]),
            choice("Wait until the appointed morning.",
            [*beat("wait",840),code("::Rokugan.debateWait();"),setv(STEP,4),obj(389),
             wait(920),msg(OBJECTIVES[3])],"Come back later."),wait(325)]


def install(e):
    p=e["#11#"]["page"][3]
    greeting,invitation=p["cmdblock"]
    c=invitation["cmdblocks"][0]
    if (p["reqs"]!=ACTIVE or len(c)!=16 or c[2].get("name")!="Matsu Speaker" or
        c[7].get("name")!="Karo" or len(c[3]["cmdblocks"])!=3 or c[8].get("itemid")!="A130" or
        c[10]!=setv("G499") or c[12].get("name")!="Akodo Kafu" or c[-1]!=setv("G498") or
        c[-2].get("rvar")!=49):
        raise ValueError("Review the debate before splitting it")
    greeting["rtKeepClock"]=True
    invitation["cmdblocks"][0]=attend([setv(STEP,1),obj(386),wait(165),*beat("assemble",2160),*c[:2]])
    # A single guard chain avoids running a second branch after changing STEP.
    fallback=[]
    for step in range(4,0,-1):
        hint=meet() if step==3 else [msg(OBJECTIVES[step-1])]
        fallback=[either([flag(STEP,step)],hint,fallback)]
    p["cmdblock"]=[either([flag(STEP,0),flag("G499",False)],[greeting,invitation],fallback)]
    for i,branch in enumerate(c[3]["cmdblocks"]):
        branch[:]=[*beat(("question","uncle","weak")[i],1060),*branch]
    reply=[*beat("claim",1470),c[2],c[3],*beat("answer",930),c[4],*beat("seats",955),
           c[5],*beat("ask",786),c[6],*beat("name",810),c[7],c[10],setv(STEP,2),obj(387)]
    gift=[*beat("approach",1120),*beat("book",2780),c[8],c[9],
          code('::rpgvar["G1797"]=(::Rokugan.clock.day()+2)*24+8;'),
          setv(STEP,3),obj(388),msg(OBJECTIVES[2])]
    listeners=[*ACTIVE,flag(STEP,1,">="),flag(STEP,2,"<=")]
    for n,(model,pos) in HALL.items():
        k=f"#{n}#"
        if k in e: raise ValueError("Occupied M511 "+k)
        pages=[page([],listeners+(FREE if n==119 else []),0)]
        if n==117: pages.append(page(attend(reply),[*ACTIVE,flag(STEP,1),flag("G499",False)]))
        if n==118: pages.append(page(attend(gift),[*ACTIVE,flag(STEP,2),flag("G499")]))
        e[k]=event(n,pos,pages,model)
    # Suppress the old time cue. Real clock time and the day of the prize
    # determine who is here and how long Shizue may choose to wait.
    c[11]["rtKeepClock"]=True
    return c[11:]


def garden(e,clue):
    armed,bare=e["#10#"],e["#11#"]
    if (armed["reqs0"]!=[flag("G498",False)] or bare["reqs0"]!=[flag("G498"),*FREE] or
        len(armed["page"])!=1 or len(bare["page"])!=1):
        raise ValueError("Review Kafu's original courtyard appearances")
    # selectPage may ignore reqs0 when a page has its own requirements.
    early=[flag("G498",False),flag(STEP,4,"!=")]
    armed["reqs0"]=early
    first=armed["page"][0]
    first["reqs"]=early
    first["cmdblock"].append(either([flag("G497"),flag(STEP,3)],
        [*beat("belt",1140),*meet()]))
    bare["reqs0"]=FREE
    bare["page"][0]["reqs"]=[flag("G498"),*FREE]
    bare["page"].append(page([*beat("attendant",1990),clue[0],*beat("empty",1640),clue[1],
        *beat("depart",1890),*clue[2:],setv(DUE,0),setv(STEP,0),wait(315)],
        [*ACTIVE,*FREE,flag(STEP,4),flag("G499")]))


def check(mid,e):
    for n,(model,pos) in (HALL if mid=="M511" else YARD).items():
        a=e.get(f"#{n}#",{})
        if a.get("mdlid")!=model or a.get("pos")!=pos or STEP not in str(a.get("page")):
            raise ValueError(f"Missing or replaced {mid} #{n}")


def retain(mid,fresh,previous):
    if mid not in ("M511","M560") or not previous: return
    old=previous["event"]
    if STEP not in str(old["#11#"]): return
    check(mid,old)
    for n,(model,pos) in (HALL if mid=="M511" else YARD).items():
        k=f"#{n}#"
        if k in fresh:
            if mid=="M511" or fresh[k].get("mdlid")!=model or fresh[k].get("pos")!=pos:
                raise ValueError(f"Occupied {mid} {k} on rebuild")
        fresh[k]=deepcopy(old[k])


def apply(maps,gvars):
    for key,label in ((STEP,"court and garden"),(DUE,"garden morning")):
        row=dict(type=2,defval=0,name="Bushido debate: "+label)
        if gvars.setdefault(key,row)!=row: raise ValueError("Occupied "+key)
    hall=maps["M511"]["event"]
    yard=maps["M560"]["event"]
    if STEP not in str(hall["#11#"]["page"][3]):
        clue=install(hall)
        if STEP not in str(yard["#11#"]): garden(yard,clue)
    for mid in ("M511","M560"): check(mid,maps[mid]["event"])


def markers():
    for step,x,z in ((0,26.,17.),(1,24.,22.),(2,25.,27.),(3,39.,14.),(4,39.,14.)):
        yield ["M511" if step<3 else "M560",x,z,
               [["G498","==",False],["G497","==",True],[STEP,"==",step]]]
