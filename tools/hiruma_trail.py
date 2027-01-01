"""Place the two Hiruma road discoveries around the original maze and brush gate."""
from copy import deepcopy
from kudo_staging import code, either, flag, msg

PREFIX="::Rokugan.hirumaTrail("
CHECK=code('W = !!::rpgstat.members.find( @( a) a && a["dataid"] == "P100");')
BEATS={"M458":{0:"stone",1:"chant",2:"father",3:"end"},
       "M460":{0:"reach",1:"part",2:"crest",3:"map",4:"end"}}
VISIT={"M458":{2:"The ground out there doesn't stay where you leave it. The chant does."},
       "M460":{0:"The trail rises into a wall of thorns. You push the branches apart.",
               3:"The broken walls of Shiro Hiruma."}}


def cue(k):
    return code(PREFIX+'"'+k+'");')


def project(room,mid,active):
    event=room["event"]["#5#"]
    page=event["page"][0]
    rows=page["cmdblock"]
    plain=[]
    for c in rows:
        if c==CHECK or c.get("code","").startswith(PREFIX):continue
        if c.get("cmd")=="cmd_if" and c["reqs"]==[flag("W")]:
            c,=c["cmdblocks"][0]
        plain.append(c)
    if mid=="M458":
        ok=(len(plain)==3 and page["trigger"]==1 and "Hiruma waymarker" in plain[0].get("text","")
            and "East. West. North. South. West, west, east." in plain[1]["text"]
            and "Father taught me" in plain[2]["text"])
    else:
        ok=(len(plain)==5 and page["trigger"]==5 and "wall of thorns" in plain[0].get("text","")
            and plain[1]=={"cmd":"cmd_compute","lvar":"G1215","op":"=","rvar":True}
            and "broken walls" in plain[2]["text"] and "Father's map" in plain[3]["text"]
            and plain[4]["cmd"]=="cmd_choices"
            and event["page"][1]["reqs"]==[flag("G1215")])
    if not ok or event["mdlid"]!="CE000":raise ValueError("Review the Hiruma road in "+mid)
    staged=[deepcopy(CHECK)]
    for i in range(len(plain)+1):
        if i in BEATS[mid]:staged.append(cue(BEATS[mid][i]))
        if i==len(plain):break
        if i in VISIT[mid]:
            staged.append(either([flag("W")],[plain[i]],[msg(VISIT[mid][i])]))
        else:staged.append(plain[i])
    if rows not in (staged,plain):raise ValueError("Incomplete Hiruma trail in "+mid)
    rows[:]=staged if active else plain


def original(room,mid):
    result=deepcopy(room)
    if mid in BEATS:project(result,mid,False)
    return result


def stage(maps):
    for mid in BEATS:
        if mid in maps:project(maps[mid],mid,True)
