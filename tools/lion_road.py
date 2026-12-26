"""Optional encounters on the shared shrine road. Leave Journal selection alone."""
from copy import deepcopy

from kudo_staging import code,flag,page,wait,setv,event,either,msg,choice

EDITED={"M250":(6,100)}
FLAGS={1810:"Descent to the reeds"}

def act(key):
    return code(f'::Rokugan.lionBeat("{key}");')

def retain(mid,fresh,previous):
    if previous is None: return
    for n in EDITED.get(mid,()):
        k=f"#{n}#"
        if k not in previous["event"]: continue
        if n>=100 and k in fresh: raise ValueError(f"Occupied {mid} {k}")
        fresh[k]=deepcopy(previous["event"][k])

def ledge(e):
    top=e["#6#"]["page"]
    if "G1810" in str(top):
        if "#100#" not in e: raise ValueError("Missing reeds")
        return
    if "#100#" in e: raise ValueError("Occupied M250 #100")
    action=top[0]["cmdblock"][1]
    take,leave=action["cmdblocks"]
    if not (len(take)==4 and take[1].get("itemid")=="I100" and take[1].get("num")==2
            and take[-1]==setv("G477") and not leave and top[1]["reqs"]==[flag("G477")]):
        raise ValueError("Check river ledge choices")
    down=[act("down"),wait(1220)]
    read=msg("(Check the bundle in the reeds, just east along the ledge.)")
    # Keep the top useful if the player leaves the bank or returns from a save.
    get=[act("reach"),wait(1940),act("climb"),wait(1270),
         code('W = ::rpgstat.members.find(@(m) m).dataid=="P103";'),
         either([flag("W")],[take[0]]),
         code('W = ::Rokugan.roomForRice();'),*take[1:],
         either([flag("W")],[msg("(The extra rice went into storage.)")])]
    take[:]=[*down,setv("G1810"),read]
    getstate=[flag("G1810"),flag("G477",False)]
    top.append(page([choice("Climb down again.",[*down,read],"Leave it.")],getstate,1))
    e["#100#"]=event(100,[120,3,10,2],[page(get,getstate)])

def apply(maps,gvars):
    for n,text in FLAGS.items():
        row=dict(type=1,defval=False,name="Lion road: "+text)
        if gvars.setdefault(f"G{n}",row)!=row: raise ValueError(f"Occupied G{n}")
    ledge(maps["M250"]["event"])
