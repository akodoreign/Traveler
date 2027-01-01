"""Stage only the original Forty Hens pages produced by people_quests."""
from copy import deepcopy
from kudo_staging import code, either, flag, msg

PREFIX="::Rokugan.fortyHens("
HOOKS={"M103":(("coop","ask","end"),("count","end")),
       "M104":(("saddle","end"),("pair","end"))}
CHECK=code('W = !!::rpgstat.members.find( @( a) a && a["dataid"] == "P100");')
VISITOR="The hens fall in behind you, two by two. Nobody on the Wall is ever going to believe this."


def plain(rows):
    return [c for c in rows if not c.get("code","").startswith(PREFIX)]


def place(rows, keys, first, active):
    bare=plain(rows)
    made=bare[:first]
    for i,row in enumerate(bare[first:]):
        if i<len(keys):
            made.append(code(PREFIX+f'"{keys[i]}");'))
        made.append(row)
    if len(bare)<first+len(keys) or rows not in (bare,made):
        raise ValueError("Incomplete Forty Hens sequence")
    rows[:]=made if active else bare


def project(room,mid,active):
    events=room["event"]
    first,last=HOOKS[mid]
    if mid=="M103":
        event=events["#5#"]
        offer,claim=(event["page"][i] for i in (1,3))
        a,b=(plain(p["cmdblock"]) for p in (offer,claim))
        if (event["mdlid"]!="EP329" or offer["reqs"]!=[flag("G054"),flag("G2520",False)]
                or claim["reqs"]!=[flag("G2521"),flag("G2522",False)]
                or len(a)!=4 or not a[1].get("text","").startswith("Gonbei sits on an empty")
                or a[2].get("name")!="Gonbei" or a[3]["cmd"]!="cmd_choices"
                or a[3]["cmdblocks"][0][0].get("lvar")!="G2520"
                or not b[0].get("text","").startswith("Thirty-eight, thirty-nine")
                or b[1].get("lvar")!="G2522" or b[2].get("itemid")!="N000"):
            raise ValueError("Review Gonbei's offer and payment")
        place(offer["cmdblock"],first,1,active)
        place(claim["cmdblock"],last,0,active)
    else:
        event=events["#94#"]
        page,=event["page"]
        prompt,battle,result=plain(page["cmdblock"])
        win,=result["cmdblocks"]
        if len(win)==5 and win[1]==CHECK:
            home,=win[2]["cmdblocks"][0]
            done=win[-1]
        else:
            home,done=win
        if (page["trigger"]!=5 or event["reqs0"]!=[flag("G2520"),flag("G2521",False)]
                or not prompt.get("text","").startswith("The goblins are trying")
                or battle["cmd"]!="cmd_battle1" or battle["mapid"]!="M102" or battle["gid"]!=6
                or result["cmd"]!="cmd_if" or result["reqs"]!=[flag("RESULT",1)]
                or not home.get("text","").startswith("The hens fall in behind")
                or done.get("lvar")!="G2521" or done["rvar"] is not True):
            raise ValueError("Review Gonbei's quarry fight and victory")
        place(page["cmdblock"],first,0,active)
        # Only the winning arm reads W. The leader of a visiting party
        # can finish the hunt without claiming Natsuko is travelling with them.
        lead,end=(code(PREFIX+f'"{k}");') for k in last)
        made=[lead,deepcopy(CHECK),either([flag("W")],[home],[msg(VISITOR)]),end,done]
        if win not in ([home,done],made):
            raise ValueError("Incomplete Forty Hens homecoming")
        win[:]=made if active else [home,done]


def stage(maps):
    for mid in HOOKS:
        if mid in maps:project(maps[mid],mid,True)


def original(room,mid):
    raw=deepcopy(room)
    if mid in HOOKS:project(raw,mid,False)
    return raw
