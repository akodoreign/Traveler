"""M141 #19. Hachiman's arrow prayers and the fresh Taint rites."""
from copy import deepcopy

from kudo_staging import code, flag
from wall_rites import CHECK


GUEST="You kneel among the arrow-prayers until the court noise fades. (MP restored.)"
FRESH="The offering water clouds over, then clears. The fresh Taint is drawn out before it can root."


def cue(k):
    return code(f'::Rokugan.hachimanRites("{k}");')


def body(room):
    ev=room["event"]["#19#"]
    page,=ev["page"]
    assert page["trigger"]==1 and ev["mdlid"]=="CE000"
    return page["cmdblock"]


def line(spoken):
    return dict(cmd="cmd_if",reqs=[flag("W")],cmdblocks=[[spoken],[dict(spoken,text=GUEST)]])


def original(room,mid):
    out=deepcopy(room)
    if mid!="M141":return out
    rows=body(out)
    if rows[0]!=cue("eaves"):return out
    opening,intro,end,menu=rows
    assert end==cue("end")
    pray,sit,leave=menu["cmdblocks"]
    for leaf,k in zip(pray[1]["cmdblocks"],("cloud","clear"),strict=True):
        first,msg,finish=leaf
        assert first==cue(k) and finish==end
        leaf[:]=[msg]
    heal,start,check,branch,finish=sit
    assert start==cue("meditate") and check==CHECK and finish==end
    spoken,=branch["cmdblocks"][0]
    assert branch==line(spoken)
    sit[:]=[heal,spoken]
    rows[:]=[intro,menu]
    return out


def stage(maps):
    if "M141" not in maps:return
    room=maps["M141"]
    rows=body(room)
    intro,menu=body(original(room,"M141"))
    assert "shrine to Hachiman. Notched arrows" in intro["text"]
    if menu["text0"]=="Pray. (Cleanse Taint)":menu["text0"]="Pray. (Draw out fresh Taint)"
    assert menu["text0"]=="Pray. (Draw out fresh Taint)" and menu["text2"]=="Leave."
    pray,sit,leave=menu["cmdblocks"]
    cleanse,branch=pray
    assert not leave and cleanse["code"]=="W = ::Rokugan.cleanseTaint();"
    assert branch["reqs"]==[dict(lvar="W",op=">=",rvar=1)]
    for leaf,k in zip(branch["cmdblocks"],("cloud","clear"),strict=True):
        msg,=leaf
        if k=="cloud" and msg["text"]=="The offering water clouds over, then clears. The Taint is gone.":
            msg["text"]=FRESH
        assert msg["text"]==(FRESH if k=="cloud" else "The water stays clear. There is nothing in you for it to take.")
        leaf[:]=[cue(k),msg,cue("end")]
    heal,spoken=sit
    assert heal["cmd"]=="cmd_hpmp" and heal["cmdtgt"]==11 and heal["pid"]=="MP"
    assert spoken["text"].startswith("Natsuko kneels among the arrow-prayers")
    sit[:]=[heal,cue("meditate"),deepcopy(CHECK),line(spoken),cue("end")]
    staged=[cue("eaves"),intro,cue("end"),menu]
    if rows[0]==cue("eaves") and rows!=staged:raise ValueError("Partial rites M141 #19")
    rows[:]=staged
