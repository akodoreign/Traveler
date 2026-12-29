"""The guest pavilion. Morning's messenger, then the unused blade."""
from copy import deepcopy
from crane_camp import access,CLEAR,touch
from kudo_staging import code,event,flag,msg,page,setv,wait

TASK="G1636"
DESC={"defval":0,"type":2,"name":"Crane guest room (1 folded letter, 2 oiled blade)"}
LETTER=[81.40,4,15.44,1]
BLADE=[85.20,4,14.6,0]
FIRST=[flag("G426"),flag("G1646",False),
       *(flag(k,False)for k in ("G428","G437","G440","G1647","G430","G434","G1207"))]
SECOND=[flag("G437"),flag("G1647",False),
        *(flag(k,False)for k in ("G430","G434","G1207"))]
READ="Take the sealed letter from the servant."
LIFT="Pick up the blade by the mat."
WAIT="Bring Rensei back to the guest pavilion."


def do(k,t=0):
    return [code(f'::Rokugan.pavilionBeat("{k}");')]+([wait(t)] if t else [])


def stage(maps,variables):
    if TASK in variables and variables[TASK]!=DESC:raise ValueError("Check the guest-room flag")
    variables[TASK]=dict(DESC)
    if "M550" not in maps:return
    room=maps["M550"]["event"]
    night=touch(room,8)
    blade=touch(room,9)
    if "#85#" in room or "#86#" in room:
        for i,pos,role in ((85,LETTER,"EP1000"),(86,BLADE,"CE000")):
            x=room.get(f"#{i}#",{})
            if (x.get("pos")!=pos or x.get("mdlid")!=role or x.get("name")!=f"*custom-{i}"
                    or TASK not in str(x.get("page"))):
                raise ValueError(f"Check guest room #{i}")
        if setv(TASK,1) not in night or setv(TASK,2) not in blade:
            raise ValueError("Check the two nights in the guest pavilion")
        return
    for n,c,tag,count,opening in ((8,night,"G1646",15,FIRST),(9,blade,"G1647",13,SECOND)):
        if (len(c)!=count or c[0]!=setv(tag) or c[2]["cmd"]!="cmd_screenfxon"
                or c[4].get("color")!=255 or c[-1]["cmd"]!="cmd_screenfxoff"
                or [cmd.get("cmdtgt") for cmd in c[6:9]]!=[11,11,11]
                or [cmd.get("val") for cmd in c[7:9]]!=[100,100]
                or c[-2].get("lvar")!="G1227"):
            raise ValueError(f"Check recovery and timing at M550 #{n}")
        p=room[f"#{n}#"]["page"][0]
        p["reqs"]=[flag(TASK,0),*deepcopy(opening[2:])]
    if night[11].get("text")=='He didn\'t sign it "Father".':
        night[11].update(text='...He didn\'t sign it "Father".',emo="sad",zoom=True)
    def place(n,req,pos,cmd,model):
        o=event(n,pos,[page([*access(WAIT),*cmd,CLEAR],req,1)],model)
        o["reqs0"]=deepcopy(req)
        o["spawndist"]=5
        room[f"#{n}#"]=o
    # The blackout and actual recovery belong to the night, not the delivery.
    # Unlocking Sanae's challenge waits until Rensei has read the letter.
    place(85,[flag(TASK,1),*FIRST],LETTER,[
        *do("accept",1670),*do("read",650),night[10],*do("seal",515),night[11],
        *do("release"),night[0],setv(TASK,0),*night[12:14]],"EP1000")
    night[:]=[*access(WAIT),*do("lie",1460),night[1],*do("dream"),*night[2:9],
              setv(TASK,1),*do("morning"),night[-1],night[9],wait(1160),
              *do("release"),msg(READ),CLEAR]
    # Show the unused blade being tended and set down. The last pickup
    # belongs to the player and precedes the dawn cue and second recovery.
    place(86,[flag(TASK,2),*SECOND],BLADE,[
        *do("lift",1085),blade[1],*blade[2:9],*do("dawn"),blade[-1],blade[9],
        wait(1070),*do("release"),blade[0],setv(TASK,0),*blade[10:12]],"CE000")
    blade[:]=[*access(WAIT),*do("oil",2580),*do("down",925),setv(TASK,2),
              *do("release"),msg(LIFT),CLEAR]


def markers(n):
    """Keep the night's inn destination until the room event starts."""
    first=n in (8,85)
    guards=FIRST if first else SECOND
    phase=1 if n==85 else 2 if n==86 else 0
    pos=LETTER if n==85 else BLADE if n==86 else [84,4,15]
    req=[[g["lvar"],g["op"],g["rvar"]] for g in (guards[1],guards[0],*guards[2:])]
    return ["M550",pos[0]*.5,pos[2]*.5,req+[[TASK,"==",phase]]]
