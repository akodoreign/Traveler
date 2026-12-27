"""The Grand Sumai's prize, then Toturi and his karo in the Hall of Honors.

Work on the installed, voiced court after court_gallery. Preserve the four
source announcements and takes, every bout and fallback, and the final rest.
"""
from copy import deepcopy
from kudo_staging import code, either, event, flag, msg, obj, page, setv, wait

STEP="G1788"
OBJECTIVES=(
    "Collect the Jade Tanto from Kaiu Yutaka on the carpet north of the hostess.",
    "Watch Toturi and his karo from the foot of the dais in the north.",
)
OPEN=[flag("G489"),flag("G491",False),flag(STEP,0,">")]
PRIZE=[*OPEN,flag(STEP,5,"<")]
DAIS=[*OPEN,flag(STEP,5)]
CAST={102:("EP570",[48,10,44,2]),103:("EP578",[50,11,54,2])}


def beat(action,ms):
    return [code(f'::Rokugan.jadeBeat("{action}");'),wait(ms)]


def check_cast(e):
    for n,(model,pos) in CAST.items():
        a=e.get(f"#{n}#",{})
        if a.get("mdlid")!=model or a.get("pos")!=pos or "jadeBeat" not in str(a):
            raise ValueError(f"Missing or occupied Grand Sumai event {n}")


def check_steps(e):
    # RPGStageEventRunner picks the page condition OR the event condition
    # for that page. A prerequisite on the page must carry its own step.
    for n,reqs in ((102,PRIZE),(103,DAIS)):
        a=e[f"#{n}#"]
        p=a["page"][0]
        required=[flag("G1883"),*reqs]
        if a.get("reqs0")!=reqs or p.get("reqs") not in ([flag("G1883")],required):
            raise ValueError(f"Check Grand Sumai page {n}")
        p["reqs"]=required


def retain(fresh,previous):
    # court_gallery.retain owns the hostess. The other two pages must
    # accompany her if this was a staged map before the rebuild.
    if not previous or STEP not in str(previous["event"].get("#11#")): return
    e=previous["event"]
    check_cast(e)
    for n in CAST:
        k=f"#{n}#"
        if k in fresh: raise ValueError(f"M511 {k} prize collision")
        fresh[k]=deepcopy(e[k])
    check_steps(fresh)


def apply(maps,gvars):
    row=dict(defval=0,type=2,name="Grand Sumai: last bout 1-3, win 4, prize received 5")
    if gvars.setdefault(STEP,row)!=row: raise ValueError("Grand Sumai state occupied")
    e=maps["M511"]["event"]
    host=e["#11#"]["page"]
    if STEP in str(host):
        check_cast(e)
        check_steps(e)
        return
    if any(f"#{n}#" in e for n in CAST): raise ValueError("Occupied Grand Sumai event")
    offer=host[1]["cmdblock"][0]
    if offer["reqs"]!=[flag("G1883")]: raise ValueError("Check gallery invitation")
    bracket=offer["cmdblocks"][0][1]["cmdblocks"][0]
    if (len(bracket)!=13 or bracket[7].get("itemid")!="W137" or "karo" not in bracket[9]["text"]
        or bracket[-3:-1]!=[setv("G491"),obj(359)] or bracket[-1]["text0"]!="Rest and save."):
        raise ValueError("Review Grand Sumai finish")
    award,receipt,whisper,*finish=bracket[7:]
    first=bracket[6]["cmdblocks"]
    second=first[0][4]["cmdblocks"]
    last=second[0][5]["cmdblocks"]
    lines=[]
    for i,branch in enumerate([first[1],second[1],last[1],last[0]],1):
        extra=[setv("G494",1)] if i==4 else []
        if (branch[:-2]!=extra or not branch[-2]["text"].startswith("Prize:")
            or branch[-1].get("name")!="Kaiu Yutaka"):
            raise ValueError(f"Review Grand Sumai result {i}")
        lines.append(branch[-2:])
        branch[:]=extra+[setv(STEP,i)]
    bracket[7:]=[obj(374)]
    host[1]["reqs"].append(flag(STEP,0))
    host.append(page([either([flag(STEP,5)],[msg(OBJECTIVES[1])],[msg(OBJECTIVES[0])])],OPEN))

    # Commit the item's receipt before any new interaction can occur. Keep
    # G491 false through this step so the Duty theft cannot fire on a detour.
    take=beat("present",840)
    for i,words in enumerate(lines,1): take.append(either([flag(STEP,i)],words))
    take+=beat("receive",1920)+[award,setv(STEP,5),obj(375),receipt]
    watch=beat("listen",2250)+[whisper]+beat("write",3070)+[
        setv(STEP,0),*finish]
    for n,commands,reqs in ((102,take,PRIZE),(103,watch,DAIS)):
        model,pos=CAST[n]
        # Explicit prerequisite keeps the judge and the three paintings
        # reachable when marker_pass follows G491 back through this page.
        a=event(n,pos,[page(commands,[flag("G1883"),*reqs])],model)
        a["reqs0"]=reqs
        e[f"#{n}#"]=a
