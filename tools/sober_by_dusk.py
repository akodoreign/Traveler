"""The walk to the treaty shrine and the Shiba commander's procession."""
from copy import deepcopy
from kudo_staging import actor, choice, code, either, event, flag, page, setv, wait

STEP="G1956"
PARADE="G1957"
TAG="sober_by_dusk"
HALF=[flag(STEP,1),flag("G633",False)]
PAY=[flag(STEP,3),flag("G633",False)]
SHOW=[flag(STEP,4),flag("G633"),flag(PARADE,False)]


def beat(name,ms):
    return [code(f'::Rokugan.duskBeat("{name}");'),wait(ms)]


def auto(n,x,z,reqs,run):
    p=page([either(deepcopy(reqs),run)],deepcopy(reqs),5 if n==214 else 6)
    a=event(n,[x,4,z,2],[p])
    # Disabled triggers must have no body. A dormant Check volume at
    # the commander's feet would block the engine's line-of-sight test.
    a.update(memo=TAG,spawndist=5,reqs0=deepcopy(reqs))
    if n==214:a["mdl"]["r"]=[0,1.,0,.72,1.,4.]
    return a


def procession(repeat):
    watch=[setv(STEP,4),*beat("form",1750),*beat("march",5790),*beat("bow",1900),
           setv(PARADE),setv(STEP,0)]
    # Dusk in RokuganDayNight is exactly 17:00–18:59. Someone who visited
    # earlier or missed a day can come back, or wait for the next one.
    return [*repeat,either([flag(PARADE,False)],[
        code('W = ::Rokugan.clock.part() == "dusk"; X = false;'),
        either([flag("W")],[choice("Watch the procession.",[setv("X")],"Leave.")],
               [choice("Wait for the procession at 5 pm.",[
                   code('::Rokugan.waitForSceneHour(17.); X = true;')],"Come back later.")]),
        either([flag("X")],watch)])]


def testimony(e):
    pages=e["page"]
    if len(pages)==2:return []
    if len(pages)!=4:raise ValueError("Review the commander's page order")
    for seen,p in zip((False,True),pages[2:]):
        if p["reqs"]!=[flag("G1730"),flag("G1732",False),flag("G1719",seen)] or p["trigger"]!=2:
            raise ValueError("Review the commander's testimony")
    return pages[2:]


def retain(mid,fresh,previous):
    # Gendo's E08 and its repeat are installed on top of the two
    # generator pages. Keep their recordings and the evidence latch intact.
    if mid!="M285" or not previous:return
    source=previous["event"].get("#24#")
    if not source:return
    rows=testimony(source)
    if not rows:return
    new=fresh["#24#"]
    if new["mdlid"]!=source["mdlid"] or new["pos"]!=source["pos"]:
        raise ValueError("Review the Shiba commander before rebuilding")
    keep=testimony(new)
    if keep and keep!=rows:raise ValueError("Review independent changes to E08")
    if not keep:new["page"].extend(deepcopy(rows))


def stage(t):
    soldier=t["#24#"]
    stone=t["#20#"]
    testimony(soldier)
    a,b=soldier["page"][:2]
    greet,pick=a["cmdblock"]
    accept,leave=pick["cmdblocks"]
    s=stone["page"][0]
    words,altar=s["cmdblock"]
    pray,kneel,turn=altar["cmdblocks"]
    if (soldier["mdlid"]!="EP378" or soldier["pos"]!=[112,4,21,2] or stone["pos"]!=[129,4,23,2]
        or len(accept)!=8 or accept[3].get("itemid")!="A111" or accept[-1]!=setv("G633")
        or accept[5].get("lvar")!="G060" or leave or turn or "cleanseTaint" not in pray[0]["code"]):
        raise ValueError("Review the treaty shrine or the commander")
    # Raw shrine_rites and the initial prayer predate the installed fresh
    # Taint explanation and the neutral reading of Haruki's existing line.
    clear=pray[1]["cmdblocks"][0][0]
    if (altar["text0"]=="Pray. (Cleanse Taint)" and
        clear["text"]=="The offering water clouds over, then clears. The Taint is gone."):
        altar["text0"]="Pray. (Draw out fresh Taint)"
        clear["text"]="The offering water clouds over, then clears. The fresh Taint is drawn out before it can root."
    if (accept[1].get("name")=="Isawa Haruki" and
        accept[1]["text"]=="The procession can wait for one prayer, commander. Walk with me to the shrine."):
        accept[1].setdefault("emo","neutral")
    if any(f"#{n}#" in t for n in range(214,218)):
        raise ValueError("The approach to the treaty shrine is occupied")
    # Route the two different menus through a single performance of
    # Haruki's line. The original Leave index and both testimony pages stay.
    short=dict(pick,cmdblocks=[[setv("X",1)],deepcopy(leave)])
    long=deepcopy(short)
    long["text2"]="Remedy. Let Sayo prepare a tonic."
    long["cmdblocks"].append([setv("X",2)])
    invite=[greet,code('W = !!::rpgstat.members.find(@(v) v && v["dataid"]=="P107"); X = 0;'),
        either([flag("W")],[long],[short]),
        either([flag("X",1)],[*accept[:2],*beat("start",1840),setv(STEP,1)]),
        either([flag("X",2)],[*beat("tonic",1940),*beat("drink",2890),setv(STEP,3)])]
    a["cmdblock"]=[either([flag(STEP,0)],invite,[code("::Rokugan.duskHint();")])]
    b["cmdblock"]=procession(b["cmdblock"])
    soldier.update(memo=TAG,spawndist=5)
    # The halfway beat normally plays as the party passes the street lamp.
    # A long detour or a save at the steps can also reach it from the altar.
    crossed=[*beat("song",1760),setv(STEP,2)]
    t["#214#"]=auto(214,120.5,20.4,HALF,[code("W = ::Rokugan.duskEscort();"),
                   either([flag("W")],deepcopy(crossed))])
    # No text prompt or save between inventory, Honor and their shared latch.
    award=[accept[3],accept[5],accept[7],setv(STEP,0),accept[4],accept[6],
           code('::Rokugan.hudNotice("Speak to the commander on the lakeside road to join the procession at 5 pm.");')]
    t["#215#"]=auto(215,112,21,PAY,award)
    for n,model,x in ((216,"EP684",109.5),(217,"EP1160",107.2)):
        e=actor(n,[x,4,20.15,1],model,deepcopy(SHOW))
        e.update(memo=TAG,spawndist=5,reqs0=deepcopy(SHOW))
        t[f"#{n}#"]=e
    wash=[either([flag(STEP,1)],crossed),*beat("path",2460),*beat("wash",2990),accept[2],
          *beat("robe",1820),*beat("return",3880),setv(STEP,3)]
    pray[1]["cmdblocks"][0][:0]=beat("cloud",3270)
    pray[1]["cmdblocks"][1][:0]=beat("clear",2430)
    kneel[:0]=beat("pray",3050)
    s["cmdblock"]=[code("W = ::Rokugan.duskEscort();"),either([flag("W")],wash,[words,altar])]
    stone.update(memo=TAG,pos=[129.55,4,21.99,2])
    stone["mdl"]["r"]=[0,1.,0,1.67,1.,.89]


def apply(maps,gvars):
    for key,reg in ((STEP,dict(type=2,defval=0,name="Sober by Dusk, on the treaty road")),
                    (PARADE,dict(type=1,defval=False,name="Saw the Shiba commander lead the procession"))):
        if gvars.setdefault(key,reg)!=reg:raise ValueError("Review "+key)
    t=maps["M285"]["event"]
    if t["#24#"].get("memo")!=TAG:stage(t)
    testimony(t["#24#"])
    if any(t.get(f"#{n}#",{}).get("memo")!=TAG for n in (20,24,214,215,216,217)):
        raise ValueError("Incomplete walk to the treaty shrine")
