"""The other army. Walk from Uji's tent to the fire before the ridge opens."""
from copy import deepcopy

from crane_camp import access, CAPTAIN, CLEAR, PARTNER, RET, check
from kudo_staging import code, either, event, flag, msg, obj, page, setv, wait

DIRECT = 'Meet Hida Yakamo by the fire, east of Uji\'s tent.'
RELAY = 'Collect the report by the fire, east of Uji\'s tent.'
WITH = code('W = ::rpgvar.G353==2 || !::rpgvar.G380;')
ACTIVE = [flag('G355'), flag('G357',False), flag('G356',1,">=")]
SITE = [124,4,25,2]


def beat(name,ms=0):
    return [code(f'::Rokugan.fireBeat("{name}");')]+([wait(ms)] if ms else [])


def hint():
    return [WITH,either([flag("W")],[msg(DIRECT)],[msg(RELAY)]),CLEAR]


def enlist(i,model,tests):
    guest=event(i,SITE[:],[page([],ACTIVE+r,0) for r in tests],model)
    guest.update(spawndist=5,reqs0=deepcopy(ACTIVE))
    return guest


def only_after_answer(commands):
    # An interrupted accusation leaves the choice available until Uji replies.
    seen=False
    for c in list(commands):
        for b in c.get("cmdblocks",[]):only_after_answer(b)
        if c.get("lvar")=="G356":
            if seen or c not in (setv("G356",1),setv("G356",2)):
                raise ValueError("Review Uji's two answers")
            seen=True
            commands.remove(c)
            commands.append(c)


def stage(maps):
    if "M214" not in maps:return
    tents=maps["M214"]["event"]
    b=check(tents,15)
    if any(f"#{i}#" in tents for i in range(134,137)):
        ok=all(f"#{i}#" in tents and tents[f"#{i}#"].get('pos')==SITE and
               tents[f"#{i}#"].get('mdlid')==model and tents[f"#{i}#"].get('reqs0')==ACTIVE
               for i,model in ((134,'CE000'),(135,'EP483'),(136,'EP347')))
        if not ok or beat("buckle")[0] not in b or WITH not in check(tents,134):
            raise ValueError("The fire by the ridge needs three free event numbers")
        return
    # A fresh story import precedes the objective and performance passes.
    if len(b)==11 and b[9].get("text","").startswith("Objective: the ridge,"):
        b.insert(10,dict(obj(26),desc="RT objective"))
    if (len(b)!=12 or b[0]!=CAPTAIN or "Daidoji Uji" not in b[2].get("text","") or
            b[4].get("cmd")!="cmd_choices" or b[6]!=WITH or b[8]!=setv("G357") or b[-1]!=CLEAR):
        raise ValueError("Review the tent and fire conversations")
    go=b[7]
    live,remote=go["cmdblocks"]
    if remote[0]!=PARTNER or "Yakamo" not in b[5]["text"] or remote[-1]!=live[1]["cmdblocks"][1][0]:
        raise ValueError("Preserve Yakamo's words in the report")
    direct,quoted=live[1]["cmdblocks"]
    if direct[1]["name"]!="Hiruma Natsuko" or quoted[1]["name"]!="Hiruma Goro":
        raise ValueError("Review the two Crab visitors")
    if b[5]["text"].endswith("already half-persuaded."):
        b[5]["text"]=b[5]["text"][:-1]+" to strike first."
    for branch in b[4]["cmdblocks"]:
        only_after_answer(branch)
    first,other=b[4]["cmdblocks"]
    truth,doubt=other[0]["cmdblocks"]
    first[0].update(emo="determined",act="point")
    truth[0].update(emo="determined",zoom=True)
    doubt[0].update(emo="neutral")
    direct[1].update(emo="happy")
    direct[1:1]=beat("answer",1040)
    quoted[1:1]=beat("answer",1040)
    live[0:0]=beat("yakamo",1570)
    remote[0:0]=beat("message",1890)
    remote[-1:-1]=beat("read",1470)
    deadline=deepcopy(b[8:])
    meeting=[*access('Bring Rensei to the campfire.'),*beat("bank",1150),b[5],WITH,go,
             *beat("done"),*deadline]
    job=event(134,SITE[:],[page(meeting,deepcopy(ACTIVE),1)])
    job.update(spawndist=5,reqs0=deepcopy(ACTIVE))
    tents["#134#"]=job
    # Custom props are selected by their pages. Cover old saves that missed
    # the entrance at the western road and therefore never sent anyone away.
    tents["#135#"]=enlist(135,"EP483",[[flag("G353",2)],[flag("G380",False)]])
    tents["#136#"]=enlist(136,"EP347",[[flag("G380"),flag("G353",2,"!=")]])
    b[:]=[*b[:2],either([flag("G356",1,">=")],[*hint(),RET]),
          *beat("buckle",1930),*b[2:4],*beat("debate",685),b[4],*beat("done"),*hint()]
    stop=tents["#3#"]["page"]
    move=stop[0]["cmdblock"][-1]
    if len(stop)!=2 or move["cmd"]!="cmd_move" or move['pos']!=[-2.0,0]:
        raise ValueError("Preserve the blockade below the ridge")
    stop.append(page([*hint(),deepcopy(move)],deepcopy(ACTIVE),5))
