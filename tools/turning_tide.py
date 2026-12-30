"""At low water. Keep the report in Garden Under Shadow and walk out to the stakes."""
from copy import deepcopy
from kudo_staging import code, either, event, flag, msg, obj, page, setv, wait
from archive_quest import CAPTAIN

PROGRESS = "G1659"
STATE = dict(name="Crane: farewell at the tide stakes (map, Goro, cup, home)", type=2, defval=0)
OPEN = [flag("G361"), flag("G362", False), flag("G385", False), flag("G434", False), flag("G1207", False)]
HOME = [flag("G384"), *OPEN]
MARK = [81.1, 3, 16.5, 2]
KEEP = code('W = "P100" in ::Rokugan.crossGuests();')
# A full team has already brought its own Goro, as have parties who
# recruited him before this assignment. Only the old loan must go home.
HAS_GORO = code('W = !::rpgvar.G1363 && !::rpgvar.G368 && ::Rokugan.partyCount()<8 && '
                '!!::rpgstat.members.find(@(p) p && p["dataid"]=="P123");')
HAS_SWORD = code('W = ::Rokugan.hasHeavensGlory();')
CLEAR = code("::rpgstage.searchpush = 0;")
END = code('::Rokugan.lowWater("end");')
RELEASE = code('::Rokugan.lowWaterRelease();')
BRIDGE = dict(cmd="cmd_mapmove",dest=dict(mapid="M212",evid=1),wipe=1,remap=True)


def beat(k, ms):
    return [code(f'::Rokugan.lowWater("{k}");'),wait(ms)]


def actors(block):
    n,g=deepcopy(block["cmdblocks"])
    # On a full script rebuild these two later stage directions have not
    # been merged yet. Preserve the exact approved silent lines and codes.
    if len(n)==15 and n[5].get("text","").startswith("My father's. A copy of one corner."):
        n.insert(5,dict(msg("She presses a folded scrap of oiled paper into his hand."),rtfx="ca51083d175a"))
        n.insert(7,dict(msg("He hands her a small porcelain cup, wrapped in white silk."),rtfx="4030ca76dfb6"))
    if (len(n)!=17 or len(g)!=4 or "Evening." not in n[0]["text"]
            or "oil" not in n[5]["text"] or "porcelain" not in n[7]["text"]
            or "sandals" not in n[13]["text"] or "crossLeave" not in n[15]["code"]
            or g[2].get("playerid")!="P123" or g[2].get("slot")!=None):
        raise ValueError("Review the map, the cup and the original two departures")
    return n,g


def reward(block):
    conversion=deepcopy(next(c for c in block if c["cmd"]=="cmd_if"))
    take,answer,blade,receipt=conversion["cmdblocks"][0]
    if take["itemid"]!="I140" or blade["itemid"]!="W130":
        raise ValueError("Review the sword conversion")
    # No speech/menu between consuming the token and issuing the blade.
    # A save with the physical weapon already in hand keeps that one copy.
    conversion["cmdblocks"]=[[HAS_SWORD,either([flag("W",False)],[take,blade,answer,receipt],[take])]]
    return conversion


def staged(n,g):
    stages=[]
    def add(i,conditions,commands,trigger=1):
        node=event(i,MARK[:],[page(commands,conditions,trigger)])
        node["spawndist"]=5
        node["reqs0"]=conditions
        stages.append(node)
    ready=[CAPTAIN,either([flag("W",False)],[msg("Bring Kakita Rensei to the tide stakes."),CLEAR,dict(cmd="cmd_ret")])]
    farewell=[*beat("goro",1310),g[0],*beat("roll",1260),g[1],
              HAS_GORO,either([flag("W")],beat("away",2100)),END,CLEAR,
              HAS_GORO,either([flag("W")],[g[2]]),RELEASE,setv(PROGRESS,4),g[3]]
    hand=[n[0],*beat("sea",1580),*n[1:5],*beat("map",2130),n[5],n[6],END,CLEAR,
          setv(PROGRESS,3),msg("Check the tide stakes again to give Natsuko the silk-wrapped cup."),CLEAR]
    add(84,[*HOME,flag(PROGRESS,1,">="),flag(PROGRESS,2,"<=")],
        [*ready,either([flag(PROGRESS,1)],hand,farewell)])
    cup=[*beat("unfold",1380),*beat("cup",1980),*n[7:13],*beat("foam",2360),*n[13:15],
         KEEP,either([flag("W")],beat("away",2100),beat("inland",2190)),END,CLEAR,setv(PROGRESS,4),
         KEEP,either([flag("W")],[n[15],RELEASE,n[16]],[RELEASE])]
    add(85,[*HOME,flag(PROGRESS,3)],[*ready,*cup])
    return stages


def stage(maps,gvars):
    if PROGRESS in gvars and gvars[PROGRESS]!=STATE:raise ValueError("G1659 in use")
    gvars[PROGRESS]=dict(STATE)
    if "M210" not in maps or "M212" not in maps:return
    room=maps["M212"]["event"]
    report=maps["M210"]["event"]["#18#"]
    opening=report["page"][1]
    b=opening["cmdblock"][0]["cmdblocks"][0]
    if any(f"#{e}#" in room for e in (84,85,86)):
        if b and b[0].get("code")=='::Rokugan.saltConfession("witness");':
            import salt_confession as sc
            b=sc.branch(sc.original(maps["M210"]))
        if (len(report["page"])!=3 or len(b)<6 or b[0].get("text","")[:11]!="Confessions"
                or not all(room.get(f"#{i}#",{}).get("name")==f"*custom-{i}" and
                           room[f"#{i}#"].get("pos")==MARK and
                           PROGRESS in str(room[f"#{i}#"]["page"]) for i in (84,85,86))):
            raise ValueError("The three tide-stake actions require free event numbers")
        return
    if (len(report["page"])!=2 or b[0]!=setv("G384") or b[6].get("cmd")!="cmd_if"
            or b[5].get("code","").find('"P100"')<0 or setv("G362") not in b):
        raise ValueError("Review the confession and the end of The Iron Cranes")
    n,g=actors(b[6])
    start=[b[5],either([flag("W")],[
        msg("Walk with Natsuko to the tide stakes halfway across the land-bridge."),setv(PROGRESS,1)],[
        msg("Meet Goro by the tide stakes halfway across the land-bridge."),setv(PROGRESS,2)]),dict(obj(24),desc="RT tide stakes"),BRIDGE]
    first=[flag("G384",False),*OPEN,flag("G1321")]
    opening["reqs"]=first
    opening["cmdblock"]=[either(first,[*b[1:5],b[0],*start])]
    branch=b[7:]
    c=branch.index(setv("G369"))
    history=deepcopy(branch[:c])
    if c==2:history.extend([msg("Objective: the Crane port. West along the coast road: the shore path leads down to it. (Chapter 3, recommended level 30)"),obj(217)])
    history[1]["text"]=history[1]["text"].replace("and learned that the woman behind it all is a Doji.",
                                                 "and learned that the two women were only ever one.")
    answer=reward(branch)
    # Old M210 writes G384 before the report and G369 immediately before the
    # blade. Never repeat the chapter or recreate a departed guest at that point.
    issued=[dict(obj(217),desc="RT tide stakes"),answer,setv("G362"),setv(PROGRESS,0)]
    finish=[either([flag("G369",False)],history+[setv("G369")]),*issued,*branch[branch.index(setv("G362"))+1:]]
    live=code('W = !!::rpgstat.members.find(@(p) p && (p["dataid"]=="P100" || p["dataid"]=="P123"));')
    stranded=[*HOME,flag(PROGRESS,0),flag("G1321")]
    report["page"].append(page([live,either([flag("W"),flag("G369",False)],deepcopy(start),deepcopy(finish))],
                               stranded,6))
    # Assign the same result if a previous visit ended between the chapter
    # rank and its reward. A complete chapter never re-enters these pages.
    a,d=staged(n,g)
    room["#84#"],room["#85#"]=a,d
    last=[*HOME,flag(PROGRESS,4),flag("G1321")]
    done=event(86,MARK[:],[page(finish,last,6)])
    done.update(spawndist=5,reqs0=last)
    room["#86#"]=done
