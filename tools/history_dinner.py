"""The Hall of Honors. Derive all performances and choices from the installed p2."""
from copy import deepcopy
from kudo_staging import choice, code, either, event, flag, msg, obj, page, setv, wait

STEP="G1795"
ACTIVE=[flag("G493"),flag("G495",False)]
SUPPER=[*ACTIVE,flag(STEP,0,">")]
CAST={113:("EP567",48),114:("EP566",52),115:("EP570",43),116:("EP571",56)}
OBJECTIVES=(
    "Hear Kafu's history by the north end of the carpet on 1F tonight.",
    "Tell your history to Nishi beside Kafu in the hall on 1F tonight.",
    "Visit the Hall of Akodo in the west wing on 1F.",
)


def timed(action):
    return [code("W = ::Rokugan.clock.hour() >= 19.;"),
            either([flag("W",False)],[
                choice("Wait until 7 pm.",[code("::Rokugan.waitForSceneHour(19.); W = true;")],"Come back later.")]),
            either([flag("W")],action),wait(305)]


def play(beat,ms):
    return [code(f'::Rokugan.historyBeat("{beat}");'),wait(ms)]


def check(e):
    for n,(model,x) in CAST.items():
        a=e.get(f"#{n}#",{})
        if a.get("mdlid")!=model or a.get("pos")!=[x,10,46,2] or STEP not in str(a.get("page")):
            raise ValueError(f"Missing or replaced M511 #{n}")


def retain(fresh,previous):
    # The gallery already retains the hostess. The west hall remains generated.
    if not previous: return
    old=previous["event"]
    if STEP not in str(old["#11#"]["page"][2]): return
    check(old)
    for n in CAST:
        k=f"#{n}#"
        if k in fresh: raise ValueError(f"Occupied M511 {k} on rebuild")
        fresh[k]=deepcopy(old[k])


def install(e):
    p=e["#11#"]["page"][2]
    greeting,invite=p["cmdblock"]
    c=invite["cmdblocks"][0]
    if (p["reqs"]!=ACTIVE or len(c)!=14 or c[3].get("name")!="Akodo Kafu" or
        "cup" not in c[8]["text"] or c[10].get("itemid")!="I156" or
        len(c[9]["cmdblocks"])!=3 or c[-2:]!=[setv("G496"),setv("G495")]):
        raise ValueError("Review the history dinner before splitting")
    # Reading 'Tonight' used to advance time even when declining the invitation.
    greeting["rtKeepClock"]=True
    welcome=[setv(STEP,1),obj(383),*play("portraits",1050),*c[:2]]
    invite["cmdblocks"][0]=timed(welcome)
    p["cmdblock"]=[either([flag(STEP,0)],[greeting,invite],
                          [either([flag(STEP,1)],[msg(OBJECTIVES[0])],[msg(OBJECTIVES[1])])])]
    speak=[*play("rise",3370),c[2],*play("kafu",840),*c[3:6],*play("quiet",720),*c[6:8],
           *play("cup",2250),c[8],*play("kneel",1370),setv(STEP,2),obj(384)]
    for branch,action in zip(c[9]["cmdblocks"],("glance","smile","hush")):
        branch[:]=[*play("tell",1240),*play(action,1210),*branch]
    answer=[*play("turn",960),c[9],*play("arrow",2350),*c[10:12],obj(385),*c[12:],setv(STEP,0)]
    for n,(model,x) in CAST.items():
        k=f"#{n}#"
        if k in e: raise ValueError(f"Occupied M511 {k}")
        pages=[page([],SUPPER,0)]
        if n<115:
            pages.append(page(timed(speak if n==113 else answer),[*ACTIVE,flag(STEP,n-112)]))
        e[k]=event(n,[x,10,46,2],pages,model)


def apply(maps,gvars):
    row=dict(type=2,defval=0,name="History dinner: speaker")
    if gvars.setdefault(STEP,row)!=row: raise ValueError(f"Occupied {STEP}")
    e=maps["M511"]["event"]
    if STEP not in str(e["#11#"]["page"][2]): install(e)
    check(e)
    # Return to the hostess after the theft, including regenerated west wings.
    west=e["#17#"]["page"][0]["cmdblock"][0]
    if west.get("reqs")!=[flag("G497",False),flag("G495")]:
        raise ValueError("Review access to the west wing")
    if "G1798" in str(west): return  # The ruling now returns to the hostess.
    commands=west["cmdblocks"][0]
    if commands[-1]!=obj(51): commands.append(obj(51))


def markers():
    for n,x,z in ((0,26.,17.),(1,24.,23.),(2,26.,23.)):
        yield ["M511",x,z,[["G495","==",False],["G493","==",True],[STEP,"==",n]]]
