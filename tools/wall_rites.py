"""Kaiu blueprints and the ancestor shrine at the Wall. No new inventory logic."""
from copy import deepcopy
from kudo_staging import code,flag

PREFIX="::Rokugan.wallRites("
CHECK=code('W = !!::rpgstat.members.find( @( v) v && v["dataid"] == "P100");')
GUEST="You kneel and listen to the sea breaking against the Wall. (MP restored.)"


def cue(k):
    return code(f'{PREFIX}"{k}");')


def bodies(room):
    events=room["event"]
    smith=events["#12#"]
    assert smith["reqs0"]==[flag("G216")] and smith["mdlid"]=="EP347"
    assert smith["page"][1]["reqs"]==[dict(lvar="NUM_I124",op=">=",rvar=1)]
    menu=smith["page"][1]["cmdblock"][1]
    assert not menu["cmdblocks"][1] and menu["text1"]=="Keep it."
    return menu["cmdblocks"][0],events["#28#"]["page"][0]["cmdblock"]


def original(room,mid):
    out=deepcopy(room)
    if mid!="M101":return out
    trade,shrine=bodies(out)
    if trade[0]==cue("plan"):
        assert trade[1]==cue("work") and trade[4]==cue("end")
        trade[:]=trade[2:4]+trade[5:]
    if shrine[0]==cue("bowl"):
        assert shrine[2]==cue("end")
        shrine[:]=[shrine[1],shrine[3]]
        pray,rest,_=shrine[1]["cmdblocks"]
        for arm,k in zip(pray[1]["cmdblocks"],("cloud","clear"),strict=True):
            assert arm[0]==cue(k) and arm[2]==cue("end")
            arm[:]=[arm[1]]
        assert rest[1]==CHECK and rest[2]["reqs"]==[flag("W")]
        named,guest=rest[2]["cmdblocks"]
        assert named[0]==cue("crab") and guest[0]==cue("guest")
        assert named[2]==guest[2]==cue("end") and guest[1]["text"]==GUEST
        rest[:]=[rest[0],named[1]]
    return out


def stage(maps):
    if "M101" not in maps:return
    room=maps["M101"]
    # The early generator places the smith by the quartermaster, and its
    # original shrine predates the fresh Taint wording in the voice pack.
    smith=room["event"]["#12#"]
    if smith["pos"]==[49,3,43,2]:smith["pos"]=[19,3,14,2]
    assert smith["pos"]==[19,3,14,2]
    previous=bodies(room)
    if previous[1][0]!=cue("bowl"):
        menu=previous[1][1]
        change=menu["cmdblocks"][0][1]["cmdblocks"][0][0]
        if menu["text0"]=="Pray. (Cleanse Taint)":
            menu["text0"]="Pray. (Draw out fresh Taint)"
        if change["text"]=="The offering water clouds over, then clears. The Taint is gone.":
            change["text"]="The offering water clouds over, then clears. The fresh Taint is drawn out before it can root."
        assert menu["text0"]=="Pray. (Draw out fresh Taint)" and "fresh Taint" in change["text"]
    old=bodies(original(room,"M101"))
    trade,shrine=deepcopy(old)
    take,hammer,give,notice=trade
    assert take==dict(cmd="cmd_itemop",itemid="I124",op=1,LV=1,num=1)
    assert give==dict(cmd="cmd_itemop",itemid="W120",op=0,LV=1,num=1)
    assert hammer["text"].startswith("An hour of hammering.")
    trade[:]=[cue("plan"),cue("work"),take,hammer,cue("end"),give,notice]
    intro,menu=shrine
    assert "jade bowl" in intro["text"] and menu["text2"]=="Leave."
    pray,rest,leave=menu["cmdblocks"]
    assert not leave and pray[0]["code"]=="W = ::Rokugan.cleanseTaint();"
    assert pray[1]["reqs"]==[dict(lvar="W",op=">=",rvar=1)]
    for seq,k in zip(pray[1]["cmdblocks"],("cloud","clear"),strict=True):
        msg,=seq
        seq[:]=[cue(k),msg,cue("end")]
    heal,spoken=rest
    assert heal["cmd"]=="cmd_hpmp" and heal["pid"]=="MP" and heal["cmdtgt"]==11
    assert spoken["text"].startswith("Natsuko kneels")
    # Follow active membership, even when she is not the walking leader.
    rest[:]=[heal,deepcopy(CHECK),dict(cmd="cmd_if",reqs=[flag("W")],cmdblocks=[
        [cue("crab"),spoken,cue("end")],
        [cue("guest"),dict(spoken,text=GUEST),cue("end")]])]
    shrine[:]=[cue("bowl"),intro,cue("end"),menu]
    if previous not in (old,(trade,shrine)):raise ValueError("Partial Wall rites on M101")
    previous[0][:],previous[1][:]=trade,shrine
