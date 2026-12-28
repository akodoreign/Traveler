"""Sea-shrine rites, the drowned sailor's box and the noon summons."""
from copy import deepcopy
from kudo_staging import code,either,event,flag,msg,page,setv,wait

TAG="coast_tide"
PENDING="G1754"
HINT="Check the lashed box at the east edge of the jetty."
READY=[flag(PENDING),flag("G699"),flag("G700",False)]
# The summons itself belongs to camellia_dawn.retain. Its memo is also
# used by phoenix_rendezvous to identify the pre-existing trial route.
LOCAL={7:"CE000",14:"EP438",15:"CE000"}


def cue(name,ms=0):
    return [code(f'::Rokugan.tideBeat("{name}");')]+([wait(ms)] if ms else [])


def guards(town):
    if any(town.get(f"#{i}#",{}).get("mdlid")!=model for i,model in LOCAL.items()):
        raise ValueError("Review the sea-shrine sites")
    if "cleanseTaint" not in str(town["#7#"]) or "G700" not in str(town["#15#"]):
        raise ValueError("Check the rites and drowned sailor")


def check(town):
    guards(town)
    if any(town.get(f"#{n}#",{}).get("memo")!=TAG for n in [*LOCAL,148]):
        raise ValueError("Check the tide sites")


def retain(mid,fresh,previous):
    if mid!="M297" or not previous: return
    old=previous["event"]
    if old["#7#"].get("memo")!=TAG: return
    check(old)
    guards(fresh)
    if "#148#" in fresh: raise ValueError("Occupied M297 #148")
    for n in [*LOCAL,148]:
        fresh[f"#{n}#"]=deepcopy(old[f"#{n}#"])


def rites(site):
    body=site["page"][0]["cmdblock"]
    opening,choices=body
    prayer,meditate,leave=choices["cmdblocks"]
    if (leave or "cleanseTaint" not in prayer[0]["code"] or
        prayer[1]["reqs"]!=[flag("W",1,">=")] or meditate[0].get("pid")!="MP"):
        raise ValueError("Review the shrine choices")
    for branch,key in zip(prayer[1]["cmdblocks"],("cloud","clear")):
        branch[:0]=cue(key,2670)
    meditate[:0]=cue("listen",2360)
    body[:]=[*cue("wind",1100),opening,choices]


def jetty(town):
    site=town["#15#"]
    early,empty=site["page"]
    opening,choices=early["cmdblock"]
    guide,leave=choices["cmdblocks"]
    if (leave or len(guide)!=7 or guide[3].get("itemid")!="A139" or
        guide[5:]!=[setv("G699"),setv("G700")] or empty["reqs"]!=[flag("G700")]):
        raise ValueError("Review the jetty blessing")
    bless,line,points,reward,got,gone,claimed=guide
    # G699 means the sailor has left. Keep a separate token for the
    # *new* pending pickup. A pre-split G699 was already paid.
    guide[:]=[bless,*cue("bless",1040),line,*cue("walk",2190),*cue("point",1830),
              points,*cue("fade",970),setv(PENDING),gone,msg(HINT)]
    early["cmdblock"]=[either([flag("G699",False),flag("G700",False)],
                              [*cue("ghost",820),opening,choices])]
    site["page"].insert(1,page([msg(HINT)],deepcopy(READY),1))
    empty["reqs"]=[flag("G700")]
    town["#14#"]["reqs0"]=[flag("G699",False),flag("G700",False)]
    # The west lane and the previous jetty arrival/exit remain clear.
    pickup=[*cue("reach",2080),*cue("open",1370),
            code('::Rokugan.tideCount <- ::rpgstat.countItems("A139",false);'),
            reward, code('W = ::rpgstat.countItems("A139",false) > ::Rokugan.tideCount;'),
            either([flag("W")],[claimed,setv(PENDING,False),got],
                   [msg("Make room in your pack, then check the box again.")])]
    pg=page([either(deepcopy(READY),pickup)],deepcopy(READY),1)
    pg["searchtext"]="Unlash the box"
    e=event(148,[109,4,8,2],[pg])
    e.update(reqs0=deepcopy(READY),spawndist=5,memo=TAG)
    e["mdl"]["r"]=[0,1.,0,.32,1.,.59]
    town["#148#"]=e


def summons(site):
    if 'tideBeat("seal")' in str(site): return
    body=site["page"][0]["cmdblock"][-1]
    delivery=body["cmdblocks"][0]
    if (body["reqs"]!=[flag("G1922")] or "sceneWalk( 139" not in str(delivery[1]) or
        "The rider holds out a sealed summons." not in delivery[5].get("text","") or
        delivery[7]!=setv("G1921") or site["pos"]!=[90,4,21,2]):
        raise ValueError("Review Council summons")
    # A touch at the shrine also used to fire the rider at grid 92,22.7.
    site["mdl"]["r"]=[0,1.,0,.45,1.,.61]
    delivery[:]=[delivery[0],*cue("approach"),*delivery[1:5],*cue("seal",1340),
                 delivery[5],*cue("accept",1330),*delivery[6:]]


def apply(maps,gvars):
    row=dict(type=1,name="Drowned sailor: box still lashed to the east pile",defval=False)
    if gvars.setdefault(PENDING,row)!=row: raise ValueError("Occupied "+PENDING)
    town=maps["M297"]["event"]
    guards(town)
    if town["#7#"].get("memo")!=TAG:
        if "#148#" in town: raise ValueError("Occupied M297 #148")
        rites(town["#7#"])
        jetty(town)
        for n in LOCAL: town[f"#{n}#"]["memo"]=TAG
    check(town)
    summons(town["#138#"])
