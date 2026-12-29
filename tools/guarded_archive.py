"""Honored Treaty City. See what the Crane yojimbo protects at night."""
from copy import deepcopy
from kudo_staging import code, choice, either, event, flag, page, setv, wait

TAG="guarded_archive"
STEP="G1959"
GUARD="EP478"
HINT=code("::Rokugan.archiveHint();")


def beat(name,ms):
    return [code(f'::Rokugan.archiveBeat("{name}");'),wait(ms)]


def setup(opening,select,sense):
    short=dict(select,cmdblocks=[[setv("X",1)],[]])
    full=deepcopy(short)
    full["text2"]="Discern (Gendo's path action)."
    full["cmdblocks"].append([setv("X",2)])
    return [
        opening,setv("X",0),
        code('W = !!::rpgstat.members.find(@(p) p && p.dataid=="P102");'),
        either([flag("W")],[full],[short]),
        either([flag("X",1)],[*beat("sense",1990),sense,setv(STEP,1),deepcopy(HINT)]),
        either([flag("X",2)],[*beat("discern",2090),setv(STEP,2),deepcopy(HINT)])]


def discover(text):
    read=[*beat("paper",1910),*beat("shade",4180),text,*beat("shut",1270),setv(STEP,3),deepcopy(HINT)]
    return [
        code("W = ::Rokugan.clock.isNight();"),
        either([flag("W",False)],[
            choice("Wait at the shutter until 7 pm.",[
                code("::Rokugan.waitForSceneHour(19.); W = true;"),wait(1060)],"Return after dark.")]),
        either([flag("W")],read)]


def apply(maps,gvars):
    reg=dict(type=2,name="The Archive at Night",defval=0)
    if gvars.setdefault(STEP,reg)!=reg:raise ValueError(STEP)
    rows=maps["M285"]["event"]
    guard=rows["#23#"]
    if guard.get("memo")==TAG:
        if rows.get("#218#",{}).get("memo")!=TAG:raise ValueError("Missing west shutter")
        return
    first,last=guard["page"]
    hello,select=first["cmdblock"]
    (sense,text,reply),leave=select["cmdblocks"]
    (thanks,item,got,done),refuse=reply["cmdblocks"]
    if (guard["mdlid"]!="EP551" or guard["pos"]!=[106,4,27,2] or "#218#" in rows or leave or refuse or
        last["reqs"]!=[flag("G632")] or "a young Asahina" not in text["text"] or
        item["itemid"]!="I171" or item["num"]!=1 or done!=setv("G632")):
        raise ValueError("Check the archive guard, original scroll and both exits")
    # Leave the first time without committing. Decline the reward to restart
    # the observation later. Otherwise the answer waits even across dawn.
    hand=[thanks,*beat("give",2440),item,done,setv(STEP,0),got]
    reply["cmdblocks"]=[[code('W = ::rpgstat.countItems("I171",false)<99;'),
        either([flag("W")],hand,[code('::Rokugan.hudNotice("Make room for the Tremor scroll, then ask the yojimbo again.",6200);')])],
        [setv(STEP,0)]]
    first["cmdblock"]=[either([flag(STEP,3)],[reply],[
        either([flag(STEP,0)],setup(hello,select,sense),[deepcopy(HINT)])])]
    guard.update(memo=TAG,mdlid=GUARD,spawndist=5)
    # A permanent cut-out in the western frame of the barred door.
    # Keep the lamp visible throughout. Only expose the Check volume while
    # there's something to investigate, leaving the two adjacent speakers clear.
    active=[flag(STEP,1,">="),flag(STEP,2,"<="),flag("G632",False)]
    screen=event(218,[104,4,26.84,2],[page(discover(text),active)])
    screen.update(memo=TAG,spawndist=5)
    screen["mdl"]["r"]=[0,1.,0,.37,1.,.294]
    rows["#218#"]=screen
