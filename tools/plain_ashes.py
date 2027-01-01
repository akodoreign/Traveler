"""Only M444's village and the two pages of the split rock."""
from copy import deepcopy

from kudo_staging import code


PREFIX="::Rokugan.plainAshes("
PAGES=((4,0),(9,0),(9,1))


def cue(key):
    return code(PREFIX+'"'+key+'");')


def body(room,n,p):
    return room["event"]["#%d#"%n]["page"][p]["cmdblock"]


def strip(seq):
    seq[:]=[c for c in seq if not c.get("code","").startswith(PREFIX)]
    for cmd in seq:
        for arm in cmd.get("cmdblocks",()):
            strip(arm)


def original(room,mid):
    out=deepcopy(room)
    if mid=="M444":
        for n,p in PAGES:
            strip(body(out,n,p))
    return out


def project(commands,n,p):
    bare=deepcopy(commands)
    strip(bare)
    if n==4:
        intro,week,hope=bare
        assert "a cat that won't come out" in intro["text"]
        assert week["name"]==hope["name"]=="Shrine peasant"
        assert "The monks have jade, and walls" in hope["text"]
        out=[cue("well"),intro,cue("sift"),week,cue("hope"),hope,cue("end")]
    elif p:
        assert len(bare)==1 and bare[0]["text"]=="The split rock. Empty now."
        out=[cue("empty"),*bare,cue("end")]
    else:
        rock,menu=deepcopy(bare)
        assert "lightning split" in rock["text"]
        assert (menu["text0"],menu["text1"])==("Climb in after it. (Athletics)","Leave it.")
        yes,no=menu["cmdblocks"]
        descend,wedge,grant,notice,done=yes
        assert not no and "their back" in descend["text"] and "bow of pale wood" in wedge["text"]
        assert (grant["cmd"],grant["itemid"],grant["num"])==("cmd_itemop","W153",1)
        assert (done["lvar"],done["rvar"])==("G1171",True)
        # The bow has cleared the rock when it enters inventory. Give the
        # original message and switch back to the field before changing page.
        yes[:]=[cue("drop"),descend,cue("wedge"),wedge,cue("take"),cue("held"),
                grant,notice,cue("end"),done]
        no.append(cue("end"))
        out=[cue("split"),rock,menu]
    if commands not in (bare,out):
        raise ValueError("Partial Plains of Thunder scene")
    commands[:]=out


def stage(maps):
    if "M444" in maps:
        for n,p in PAGES:
            project(body(maps["M444"],n,p),n,p)
