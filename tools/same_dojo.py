"""M285's two training partners and their unexpectedly long correspondence."""
from copy import deepcopy
from kudo_staging import code, either, flag, setv, wait

STEP = "G1958"
TAG = "same_dojo"
HIDA = "EP1142"
SHIBA = "EP504"
# Pairs of outbound / reply. The last pair is for a visitor without
# Haruki. No companion is required to finish an accepted delivery.
BLESS, CHARM, OTHER = 1, 3, 5


def beat(name, duration):
    return [code(f'::Rokugan.dojoBeat("{name}");'), wait(duration)]


def inquire(who):
    return code(f'W = !!::rpgstat.members.find(@(p) p && p.dataid=="{who}");')


def stage(t):
    crab, phoenix = t["#21#"], t["#22#"]
    intro, ask, thanks = crab["page"]
    meet, = phoenix["page"]
    lead, pick = ask["cmdblock"]
    yes, leave = pick["cmdblocks"]
    haruki, narration, helmet, reward, done = yes
    if (crab["mdlid"]!="EP392" or phoenix["mdlid"]!="EP378" or
        crab["pos"]!=[118,4,27,2] or phoenix["pos"]!=[124,4,27,2] or
        intro["cmdblock"][-1]!=setv("G643") or meet["cmdblock"][-1]!=setv("G644") or
        ask["reqs"]!=[flag("G643"),flag("G644"),flag("G631",False)] or thanks["reqs"]!=[flag("G631")] or
        haruki["name"] not in ("Haruki","Isawa Haruki") or "walks the Hida's message" not in narration["text"] or
        helmet.get("itemid")!="A110" or done!=setv("G631") or leave):
        raise ValueError("Review the bushi, original speeches and reward at the treaty dojo")
    if haruki["name"]=="Haruki":
        haruki["name"]="Isawa Haruki"
    haruki.setdefault("emo","happy")
    # Keep both original option indices, even when Rensei is visiting.
    short=dict(pick,cmdblocks=[[setv("X",BLESS)],[]])
    long=deepcopy(short)
    long["text2"]="Charm. Let Rensei take the message."
    long["cmdblocks"].append([setv("X",CHARM)])
    hint=code("::Rokugan.dojoHint();")
    request=[
        lead,setv("X",0),inquire("P101"),either([flag("W")],[long],[short]),
        either([flag("X",BLESS)],[inquire("P104"),
            either([flag("W")],[haruki],[setv("X",OTHER)])]),
        either([flag("X",0,">")],[code("::Rokugan.dojoStart(X);"),wait(2550),
            code('::rpgvar["G1958"] = X;'),deepcopy(hint)])]
    # Receipt stays pending until both the helmet and completion latch
    # can be written without an intervening message, choice or save.
    finish=[*beat("return",2430),*beat("pair",3340),inquire("P104"),
            either([flag(STEP,BLESS+1),flag("W")],[narration]),
            *beat("helmet",2360),helmet,done,setv(STEP,0),reward]
    pending=code("W = ::Rokugan.dojoLeg();")
    ask["cmdblock"]=[pending,either([flag("W",2)],finish,
                    [either([flag("W",1)],[deepcopy(hint)],request)])]
    intro["cmdblock"][:0]=beat("notice",1300)
    # Keep the Shiba's first observation and repeat accessible after the
    # errand. On his reply the player has to go back to the Hida.
    delivery=[*beat("deliver",2090),*beat("read",1790),*beat("reply",2300),
              inquire("P104"),either([flag(STEP,BLESS),flag("W",False)],[setv(STEP,OTHER)]),
              dict(setv(STEP,1),op="+="),deepcopy(hint)]
    meet["cmdblock"]=[deepcopy(pending),either([flag("W",1)],delivery,
        [either([flag("W",2)],[deepcopy(hint)],[*beat("glance",1300),*meet["cmdblock"]])])]
    # The two soldiers are not the nearby commander or either paid hire.
    crab.update(mdlid=HIDA,memo=TAG,spawndist=5,pos=[116.3,4,26.88,2])
    phoenix.update(mdlid=SHIBA,memo=TAG,spawndist=5,pos=[123.16,4,24.9,2])


def apply(maps,gvars):
    reg=dict(name="Same Dojo, carrying a message",type=2,defval=0)
    if gvars.setdefault(STEP,reg)!=reg:
        raise ValueError("Review "+STEP)
    t=maps["M285"]["event"]
    if t["#21#"].get("memo")!=TAG:
        stage(t)
    if t["#22#"].get("memo")!=TAG:
        raise ValueError("Missing Shiba partner")
