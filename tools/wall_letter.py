"""Natsuko's return and the Kaiu summons at the Wall gate, M101 #31."""
from copy import deepcopy
from kudo_staging import code,flag

PREFIX="::Rokugan.wallLetter("
KEYS={1:"road",2:"early",3:"rest",4:"eye",5:"hard",6:"seal",7:"runner",
      9:"castle",10:"leave",11:"fortune",12:"nobody",13:"me",14:"end"}
EXP="A karo is a lord's chief steward. This one serves the Champion of the whole Crab Clan."
COAST=("Word on the road: new creatures have moved into Coast Road since you passed - "
       "tougher than before (Lv 6-9). Good hunting, if you need seasoning before what comes next.")
TONE={3:"happy",5:"happy",7:"neutral",10:"neutral",11:"happy",12:"neutral",13:"happy"}


def cue(k):
    return code(f'{PREFIX}"{k}");')


def body(room):
    ev=room["event"]["#31#"]
    page,=ev["page"]
    assert ev["pos"]==[92,3,8,2] and page["trigger"]==5
    cond,=page["cmdblock"]
    assert cond["reqs"]==[flag("G054",False),flag("G053")]
    actions,=cond["cmdblocks"]
    return actions


def original(room,mid):
    out=deepcopy(room)
    if mid!="M101":return out
    actions=body(out)
    if actions[1]==cue("road"):
        for i,k in KEYS.items():
            assert actions[i]==cue(k)
            actions.pop(i)
    return out


def normalize(a):
    # Fresh script_scene has no glossary or moods. The ladder pass may
    # already have installed its hint. Retain every original command.
    if a[8].get("name")=="Hida Sachiko":
        a.insert(8,dict(a[6],text=EXP))
    if a[-1].get("lvar")=="G054":
        a.append(dict(a[6],desc="RT ladder hint",text=COAST))
    assert len(a)==18 and a[8]["text"]==EXP and a[17]["desc"]=="RT ladder hint" and a[17]["text"]==COAST
    assert a[0]==a[16]==dict(cmd="cmd_compute",lvar="G054",op="=",rvar=True)
    assert a[1]["text"].startswith("Hiruma Natsuko returns:")
    assert a[6]["text"].startswith("A Runner in Kaiu colours")
    assert a[7]["name"]=="Runner" and "Kaiu Takakana" in a[7]["text"]
    assert a[13]["text"]=="Oh... Huh. That would be me."
    assert a[14]["text"]=='"Eggs and Shadows" - complete.' and a[15]["text"].startswith("Sent on leave")
    for i,mood in TONE.items():
        a[i].setdefault("emo",mood)
        assert a[i]["emo"]==mood
    for i in (3,5,10,12,13):assert a[i]["name"]=="Hiruma Natsuko"
    for i in (2,4,9,11):assert a[i]["name"]=="Hida Sachiko"


def stage(maps):
    if "M101" not in maps:return
    room=maps["M101"]
    actions=body(room)
    old=body(original(room,"M101"))
    normalize(old)
    for i,k in reversed(KEYS.items()):old.insert(i,cue(k))
    if any(PREFIX in c.get("code","") for c in actions) and actions!=old:
        raise ValueError("partial M101 #31 return")
    actions[:]=old
