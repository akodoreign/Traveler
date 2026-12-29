"""The three cups and the red challenge in Lady Sanae's rooms."""
from copy import deepcopy
from crane_camp import access, CLEAR
from kudo_staging import code, event, flag, msg, page, setv, wait

SITE = [81.5,10,42.5,0]
AFTER = [flag(v,False) for v in ("G437","G1647","G430","G434","G1207")]
OPEN = [flag("G440",False),flag("G1646"),flag("G428",False),flag("G429",False),*AFTER]
LETTER = [flag("G437",False),flag("G440"),flag("G428"),*AFTER[1:]]
GUIDE = "Take the red-sealed challenge from the servant."
AWAY = "Bring Rensei back to receive his father's challenge."


def action(key,ms=0):
    return [code(f'::Rokugan.redSeal("{key}");')] + ([wait(ms)] if ms else [])


def fix_reading(cmds):
    """A fresh build applies the same readings used by the released scene."""
    yes,no = cmds[5]["cmdblocks"]
    yes[:] = [c for c in yes if c.get("text") != "Later, Lady Sanae, alone, draws a second copy from her sleeve."]
    if yes[0].get("text") == "...Yes, Father.":
        yes[0].update(emo="sad",act="rei")
    if no[0].get("text") == "No, Father.":
        no[0].update(emo="determined",zoom=True)
    reply, = cmds[9]["cmdblocks"][0]
    if reply.get("text") == '"To his son." He\'s never written that before.':
        reply.update(name="Kakita Rensei",text='"To his son." He has never once written that to me.',emo="sad",zoom=True)


def stage(maps):
    if "M507" not in maps:
        return
    room = maps["M507"]["event"]
    gate = room["#13#"]["page"][1]
    cond, = gate["cmdblock"]
    c, = cond["cmdblocks"]
    if "#97#" in room:
        o = room["#97#"]
        if (o.get("pos") != SITE or o.get("mdlid") != "EP1000" or o.get("name") != "*custom-97"
                or o.get("reqs0") != LETTER or action("open")[0] not in o["page"][0]["cmdblock"]
                or cond["reqs"] != OPEN or action("tea")[0] not in c):
            raise ValueError("Check the challenge at M507 #97")
        return
    if (len(c) not in (17,19) or c[0]!=setv("G440") or c[6]!=setv("G428") or c[13]!=setv("G437")
            or c[8].get("reqs")!=[flag("G429")] or c[9].get("reqs")!=[flag("G429",False)]
            or c[-1].get("lvar")!="G1227" or c[-2].get("cmd")!="cmd_showmsg"):
        raise ValueError("Check Masanori's challenge and the guest room objective")
    fix_reading(c)
    yes,no = c[5]["cmdblocks"]
    if len(yes)!=6 or len(no)!=3 or yes[3]!=setv("G429") or yes[4].get("itemid")!="I147":
        raise ValueError("Check the two decisions about the manuscript")
    # The father receives the book once, or Rensei keeps it for the duel.
    yes[:] = [*action("bow",795),yes[0],*action("give",1080),yes[1],
              *action("receive",965),*yes[2:5],*action("order"),yes[5]]
    no[:] = [*action("keep",515),no[0],*action("silence",1185),no[1],
             *action("order"),no[2]]
    # Leave the original save choice, continuation and next direction together.
    receive = [
        *access(AWAY),*action("accept",1480),*action("open",810),c[8],
        *action("sign",533),c[9],*action("evening",790),c[10],
        *action("blade",680),*c[11:13],*action("release"),CLEAR,*c[13:]
    ]
    messenger = event(97,list(SITE),[page(receive,deepcopy(LETTER),1)],"EP1000")
    messenger["reqs0"] = deepcopy(LETTER)
    messenger["spawndist"] = 5
    room["#97#"] = messenger
    gate["reqs"] = [*deepcopy(OPEN),flag("G1321")]
    cond["reqs"] = deepcopy(OPEN)
    c[:] = [
        *access(),c[0],*action("tea",1765),c[1],*action("accuse",538),*c[2:5],
        *action("answer"),c[5],*action("leave",1335),c[6],c[7],
        *action("arrival",1525),*action("release"),msg(GUIDE),CLEAR
    ]


def original(room):
    """Project the two pages onto their former addresses for cue comparison."""
    e = deepcopy(room["#13#"])
    c = e["page"][1]["cmdblock"][0]["cmdblocks"][0]
    s = deepcopy(room["#97#"]["page"][0]["cmdblock"])
    def speech(block):
        out = []
        for cmd in block:
            if cmd.get("code","").startswith("::Rokugan.redSeal(") or cmd.get("cmd")=="cmd_wait" or cmd==CLEAR:
                continue
            out.append(cmd)
        return out
    old = speech(c[2:-2])+speech(s[2:])
    for part in old[5]["cmdblocks"]:
        part[:] = speech(part)
    e["page"][1]["reqs"] = deepcopy(OPEN[:2])
    e["page"][1]["cmdblock"][0]["reqs"] = deepcopy(OPEN[:2])
    c[:] = old
    return e


def markers(n):
    x,z = (37.,20.) if n==13 else (SITE[0]/2,SITE[2]/2)
    tests = OPEN if n==13 else LETTER
    return ["M507",x,z,[[g["lvar"],g["op"],g["rvar"]] for g in tests]]
