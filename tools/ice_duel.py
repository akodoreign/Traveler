"""Ice Duel. Two families on the treaty city lake, one reward for either peace."""
from kudo_staging import code, choice, either, event, flag, msg, page, setv, wait

STEP="G1839"
TAG="ice_duel"
WEST,EAST,AGREED,WON,PAID=range(1,6)
LINE="(Two children face each other on the lake ice with wooden swords: a blood-feud, at nine years old. A duelist's hand or a charming tongue could stop it.)"


def beat(key,ms):
    return [code(f'::Rokugan.iceBeat("{key}");'),wait(ms)]


def notice(text):
    return code(f'::Rokugan.hudNotice("{text}",6500);')


def present(pid):
    return code(f'W = !!::rpgstat.members.find(@(p) p && p.dataid=="{pid}");')


def options(entries):
    return dict(choice(*entries[0],*entries[1]),cmdblocks=[body for _,body in entries],
                **{f"text{i}":text for i,(text,_) in enumerate(entries) if i>=2})


def hint():
    return code("::Rokugan.iceHint();")


def round_of_guards(rehearse=False):
    # Keep the guard raised while the player considers the answer. No timer,
    # damage, battle rating or changes to the party's actual equipment.
    ask=options([("Guard high.",[setv("W",True)]),("Guard low.",[setv("W",False)]),
                 ("Step back.",[setv("X",0)])])
    motion="practice" if rehearse else "signal"
    return [*beat(motion,1010),ask,either([flag("X",0,"!=")],[
        code("W = ::Rokugan.iceGuard(W);"),wait(1440),
        either([flag("W",False)],[setv("X",0)])])]


def duel():
    return [
        choice("Practice. Match the raised blade.",[setv("X",1)],
               "Duel. Match two guards in a row.",[setv("X",2)]),
        *beat("relief",2560),
        either([flag("X",1)],round_of_guards(True),[
            *round_of_guards(),
            either([flag("X",2)],round_of_guards()),
            either([flag("X",2)],[setv(STEP,WON)])]),
        *beat("retire",2260),
        either([flag(STEP,WON)],[hint()],[
            either([flag("X",1)],[notice("A clean block. Check the pennant again to take the challenge.")],
                   [notice("No one hurt. Check the pennant for another try.")])])]


def opening():
    leave=("Leave.",[])
    guide=("Charm. Speak to both parents.",[hint()])
    play=("Duel. Let Shizue take a child's place.",[setv("X",1)])
    return [*beat("lake",1090),msg(LINE),setv("X",0),present("P103"),
            either([flag("W")],[present("P101"),either([flag("W")],
                [options([play,guide,leave])],[options([play,leave])])],[
                present("P101"),either([flag("W")],[options([guide,leave])],[hint()])]),
            either([flag("X",1)],duel())]


def parent(side):
    other=EAST if side==WEST else WEST
    name="west" if side==WEST else "east"
    # The messenger can carry a parent's promise to the other household
    # even after Rensei leaves. Either family can be approached first.
    first="Ask the father to call a truce." if side==WEST else "Ask the mother to accept a truce."
    second="Take the mother's word to him." if side==WEST else "Give her the father's pledge."
    return [either([flag(STEP,0)],[
            present("P101"),either([flag("W")],[
                choice("Charm. "+first,[*beat(name,2680),setv(STEP,side),hint()],"Leave.")],[hint()])],[
            either([flag(STEP,other)],[
                choice(second,[*beat(name,2680),setv(STEP,AGREED),hint()],"Leave.")],[hint()])])]


def finish():
    # One transaction, including after returning with a different party.
    item=dict(cmd="cmd_itemop",op=0,itemid="W114",LV=1,num=1)
    return [*beat("bow",2620),*beat("yumi",2360),item,dict(setv("G060",2),op="+="),
            setv(STEP,PAID),notice("The families made peace. Received a Rattan Yumi and Honor +2.")]


def apply(maps,gvars):
    reg=dict(type=2,name="Ice Duel at the treaty city lake",defval=0)
    if gvars.setdefault(STEP,reg)!=reg:raise ValueError(STEP)
    row=maps["M285"]["event"]
    old=row["#25#"]
    if old.get("memo")==TAG:
        if any(row.get(f"#{n}#",{}).get("memo")!=TAG for n in (219,220)):
            raise ValueError("Missing family at the lake")
        return
    if (old.get("msg")!=LINE or old["mdlid"]!="EP463" or old["pos"]!=[86,4,14,2] or old.get("reqs0")
            or "#219#" in row or "#220#" in row):
        raise ValueError("Check lake ice and both family positions")
    e=event(25,old["pos"],[page([either([flag(STEP,PAID)],[hint()],[
        either([flag(STEP,AGREED,">=")],finish(),opening())])],trigger=1)])
    e.update(memo=TAG,spawndist=5)
    e["mdl"]["r"]=[0,1.,0,.49,1.,.43]
    row["#25#"]=e
    for n,side,model,x in ((219,WEST,"EP698",83.7),(220,EAST,"EP338",88.44)):
        p=event(n,[x,4,14.18,2],[page(parent(side),trigger=1)],model)
        p.update(memo=TAG,spawndist=5)
        row[f"#{n}#"]=p
