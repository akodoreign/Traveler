"""The women's shrine on the Wall path, M147 #8."""
from copy import deepcopy
from kudo_staging import code,flag
from wall_rites import CHECK

PREFIX="::Rokugan.shrineLantern("
SIT="You sit on the cold steps and listen to the quiet of the mountain. (MP restored.)"
LIGHT="You light a paper lantern for Ide Keiyomi and set it on the step. The wind leaves it alone."
DANCE="You bow to the woman who dared to dance at court."


def cue(k):
    return code(f'{PREFIX}"{k}");')


def body(room):
    event=room["event"]["#8#"]
    assert event["pos"]==[63,12,27,2] and event["reqs0"]==[flag("G216")]
    page,=event["page"]
    return page["cmdblock"]


def original(room,mid):
    out=deepcopy(room)
    if mid!="M147":return out
    actions=body(out)
    if actions[0]!=cue("steps"):return out
    begin,intro,end,menu=actions
    assert end==cue("end")
    actions[:]=[intro,menu]
    pray,sit,light,leave=menu["cmdblocks"]
    for seq,k in zip(pray[1]["cmdblocks"],("cloud","clear"),strict=True):
        assert seq[0]==cue(k) and seq[2]==end
        seq[:]=[seq[1]]
    heal,start,check,branch,finish=sit
    assert start==cue("sit") and check==CHECK and end==finish
    assert branch["reqs"]==[flag("W")] and branch["cmdblocks"][1][0]["text"]==SIT
    sit[:]=[heal,*branch["cmdblocks"][0]]
    begin,check,first,turn,again,last,finish=light
    assert begin==cue("light") and end==finish and turn==cue("tribute") and check==again==CHECK
    for cond,text in ((first,LIGHT),(last,DANCE)):
        assert cond["reqs"]==[flag("W")] and cond["cmdblocks"][1][0]["text"]==text
    light[:]=[*first["cmdblocks"][0],*last["cmdblocks"][0]]
    return out


def line(spoken,guest):
    narrator=dict(cmd="cmd_showmsg",key="message_talk",name="",text=guest,uiclose=2)
    return [deepcopy(CHECK),dict(cmd="cmd_if",reqs=[flag("W")],cmdblocks=[[spoken],[narrator]])]


def stage(maps):
    if "M147" not in maps:return
    room=maps["M147"]
    actions=body(room)
    intro,menu=body(original(room,"M147"))
    assert intro["text"].startswith("The women's shrine. Someone has swept")
    assert menu["text2"]=="Light a lantern for Ide Keiyomi."
    if menu["text0"]=="Pray. (Cleanse Taint)":menu["text0"]="Pray. (Draw out fresh Taint)"
    assert menu["text0"]=="Pray. (Draw out fresh Taint)"
    pray,sit,light,leave=menu["cmdblocks"]
    assert not leave and pray[0]["code"]=="W = ::Rokugan.cleanseTaint();"
    assert pray[1]["reqs"]==[dict(lvar="W",op=">=",rvar=1)]
    for seq,k in zip(pray[1]["cmdblocks"],("cloud","clear"),strict=True):
        msg,=seq
        if msg["text"]=="The offering water clouds over, then clears. The Taint is gone.":
            msg["text"]="The offering water clouds over, then clears. The fresh Taint is drawn out before it can root."
        seq[:]=[cue(k),msg,cue("end")]
    hpmp,spoken=sit
    assert hpmp["cmd"]=="cmd_hpmp" and hpmp["cmdtgt"]==11 and hpmp["pid"]=="MP"
    assert spoken["text"].startswith("Natsuko sits")
    sit[:]=[hpmp,cue("sit"),*line(spoken,SIT),cue("end")]
    set_down,address=light
    assert set_down["text"].startswith("Natsuko lights a paper lantern")
    assert address["name"]=="Hiruma Natsuko" and address["text"]=="You danced. Nobody else in that castle had the nerve."
    address.setdefault("emo","worried")
    assert address["emo"]=="worried"
    light[:]=[cue("light"),*line(set_down,LIGHT),cue("tribute"),*line(address,DANCE),cue("end")]
    staged=[cue("steps"),intro,cue("end"),menu]
    if actions[0]==cue("steps") and actions!=staged:
        raise ValueError("Partial shrine M147 #8")
    actions[:]=staged
