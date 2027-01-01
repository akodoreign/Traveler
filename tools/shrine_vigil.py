"""The women's shrine on the mountain. Existing choices run on the stairs."""
from copy import deepcopy

from kudo_staging import code,flag,setv

OPEN=("sandals","knee","bow","robe","servants","taint","door")
PLEAS=(("named","admit","silent","half"),("yogo","yes","think","knew"),
       ("night","heard","sad","twice"))
WATCH=("beads","kuni","splinter","roots","prayer","someone","kuhime","mud","rise",
       "map","father","clan","object","daimyo","light","depart")
ENDING=(("kneel","promise"),("road",))


def cue(k):
    return code(f'::Rokugan.shrineVigil("{k}");')


def visit(commands,indices,live):
    targets={i:cue(k) for i,k in indices}
    bare=[row for row in commands if row not in targets.values()]
    arranged=bare.copy()
    for i,row in reversed(targets.items()):
        arranged.insert(i,row)
    if commands not in (bare,arranged):raise ValueError("Partial shrine vigil")
    commands[:]=arranged if live else bare
    return bare


def weave(room,live):
    page=room["event"]["#84#"]["page"][1]
    if flag("G1663") not in page["reqs"] or flag("G1664",False) not in page["reqs"]:
        raise ValueError("Review the shrine entrance")
    inner,=page["cmdblock"]
    b=visit(inner["cmdblocks"][0],[*enumerate(OPEN,1),*enumerate(WATCH,9),(26,"end")],live)
    if (b[0]!=setv("G1664") or b[26]!=setv("G1664") or
        b[25]["text0"]!="Kneel by the sandals." or b[-1]["dest"]["mapid"]!="M101"):
        raise ValueError("Review the kneel and the return gate")
    named,rest=b[8]["cmdblocks"]
    yogo,delay=rest[0]["cmdblocks"]
    pairs=zip((named,yogo,delay,*b[25]["cmdblocks"]),PLEAS+ENDING,strict=True)
    for group,angles in pairs:
        bare=visit(group,enumerate(angles),live)
        if len(bare)!=len(angles) or not all(c["cmd"]=="cmd_showmsg" for c in bare):
            raise ValueError("Review verdict and departure")


def stage(maps):
    if "M147" in maps:weave(maps["M147"],True)


def original(room,mid):
    raw=deepcopy(room)
    if mid=="M147":weave(raw,False)
    return raw
