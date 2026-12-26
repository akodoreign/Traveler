"""Haruki on the shared Lion road. Separate the crate, order, lid and Bless."""
from copy import deepcopy

from kudo_staging import code,flag,page,wait,setv,obj,event,either

OBJECTIVES=(
    "Examine the charred supply crate east of Kamasari on the riverbank.",
    "Ask Kamasari about the Crane marks on the crate.",
    "Pick up the stamped lid on the bank west of the guards.",
    "Speak to the old shrine keeper in the rubble east of the steps.",
    "Lead the shrine keeper's light to the broken guardian at the steps.",
)
NAMES=("Search the ashes","Crane supply marks","Crates in the river",
       "Keeper of the broken shrine","Keeper follows Haruki")
EDITED=(3,4,8,9,10,11,12,13,*range(92,100))
BANK=[flag("G585"),flag("G1661"),flag("G597",False)]
SHRINE=[flag("G585"),flag("G597"),flag("G598",False)]
MARKER="""    if(pid=="P104" && ::rpgvar["G585"] && !::rpgvar["G598"] && "M250" in road.dist){
        local rv=::rpgvar;
        if(rv["G597"]){
            if(rv["G1899"]) return ["M250",34.5,12.];
            if(rv["G1898"]) return ["M250",37.5,11.5];
            return ["M250",33.5,10.5];
        }
        if(rv["G1661"] && rv["G1895"]){
            if(rv["G1897"]) return ["M250",48.,6.];
            if(rv["G1896"]) return ["M250",51.,7.5];
            return ["M250",54.5,7.];
        }
        if(rv["G1661"]) return ["M250",51.,8.];
    }
"""


def beat(key):
    return code(f'::Rokugan.riverBeat("{key}");')


def retain(fresh,previous):
    if previous is None: return
    for n in EDITED:
        k=f"#{n}#"
        if k not in previous["event"]: continue
        if n>=92 and k in fresh: raise ValueError(f"Occupied M250 {k}")
        fresh[k]=deepcopy(previous["event"][k])


def figure(e,n,pos,model,reqs,actions=None):
    npc=event(n,pos,actions or [page([],None,0)],model)
    npc.update(reqs0=reqs,spawndist=5)
    e[f"#{n}#"]=npc


def apply(maps,gvars):
    for n,text in enumerate(NAMES,1895):
        row=dict(type=1,defval=False,name="Magonojo: "+text)
        if gvars.setdefault(f"G{n}",row)!=row: raise ValueError(f"Occupied G{n}")
    e=maps["M250"]["event"]
    if "G1895" in str(e["#11#"]):
        if not all(f"#{n}#" in e for n in EDITED): raise ValueError("Incomplete M250")
        return
    if any(f"#{n}#" in e for n in range(92,100)): raise ValueError("M250 actor slots in use")
    bank=e["#11#"]["page"][0]["cmdblock"][0]
    shrine=e["#13#"]["page"][0]["cmdblock"][0]
    a=bank["cmdblocks"][0]
    b=shrine["cmdblocks"][0]
    if not (len(a)==11 and a[0]==setv("G597") and a[4]["name"]=="Isawa Kamasari"
            and a[8]["cmdblocks"][0][0]["itemid"]=="I165" and a[-1]["rvar"]==42
            and len(b)==16 and b[0]==setv("G598") and b[4]["cmdblocks"][0][0]==setv("G589")
            and b[7]["gid"]==77 and b[-1]["rvar"]==43 and "1043" in b[11].get("code","")
            and [e[f"#{n}#"]["mdlid"] for n in (8,9,10,12)]==["EP504","EP504","EP557","EP438"]):
        raise ValueError("Check the shrine road performances, branches and save continuation")

    # Keep the original road triggers and leave the Lion clues #3/4/6 reachable.
    bank["reqs"]=[*bank["reqs"],flag("G1895",False)]
    bank["cmdblocks"][0]=[beat("ash"),wait(1320),a[1],setv("G1895"),obj(369)]
    examine=[*BANK,flag("G1895"),flag("G1896",False)]
    find=[beat("reflect"),wait(2200),a[2],a[3],setv("G1896"),obj(370)]
    e["#92#"]=event(92,[109,4,14,2],[page(find,examine)])
    # The existing G585 / !G598 gates leave the witnesses on the bank
    # after either lid choice. Their evidence cannot be picked up again.
    boss=e["#10#"]
    boss["pos"]=[102,4,15,2]
    order=[*BANK,flag("G1896"),flag("G1897",False)]
    # The original lookout and cold chains share these interaction cones.
    # Give the required action priority for exactly its own step.
    e["#4#"]["page"].append(page([beat("point"),wait(790),a[4],beat("toss"),wait(3380),
                               setv("G1897"),obj(371)],order))
    keep,release=a[8]["cmdblocks"]
    keep[:]=[beat("save"),wait(1180),*keep]
    release[:]=[beat("drop"),wait(1720),*release]
    take=[beat("lift"),wait(1530),*a[5:9],a[0],*a[9:]]
    e["#93#"]=event(93,[96,4,12,2],[page(take,[*BANK,flag("G1897")])])
    # A full party at the muster can reach both exchanges without the guest.
    figure(e,94,[98,4,13,2],"EP318",[flag("G585"),flag("G1661"),flag("G598",False),
                                      flag("G1351",False)])

    shrine["reqs"]=[*shrine["reqs"],flag("G1898",False)]
    shrine["cmdblocks"][0]=[beat("cold"),wait(2420),b[1],setv("G1898"),obj(372)]
    blessing=b[4]["cmdblocks"][0]
    rise=blessing[5]
    blessing[:]=[beat("bless"),wait(1340),*blessing[1:4],beat("bow"),wait(1660),
                 blessing[0],setv("G1899"),wait(580),blessing[4],obj(373)]
    # The wisp follows after the elder bows. Its saved gate also reconstructs
    # the escort after going to another map before fighting the stones.
    meet=[*SHRINE,flag("G1898"),flag("G1899",False)]
    figure(e,95,[75,4,23,2],"EP616",[*SHRINE,flag("G1899",False)],
           [page([],None,0),page([beat("listen"),wait(920),*b[2:5]],meet)])
    guard=[*SHRINE,flag("G1899")]
    e["#3#"]["page"].append(page([],guard,0))
    e["#12#"]["reqs0"]=guard
    e["#12#"]["spawndist"]=5
    for n,x in zip((97,98,99),(65,69,73)):
        figure(e,n,[x,4,23,2],"EP448",guard)
    # The original fight, win dialogue, checkpoint and its exact continuation
    # stay together. The chapter cannot advance on approaching the shrine.
    fight=[beat("rise"),wait(2160),rise]
    fight.extend([*b[5:8],beat("rest"),wait(1070),*b[8:11],b[0],*b[11:]])
    e["#96#"]=event(96,[69,4,24,2],[page(fight,guard)])
