"""M504 #22. Three findings at Winter Court, one night to follow the mud."""
from copy import deepcopy
from kudo_staging import code,flag

PREFIX="::Rokugan.winterHearing("
INTRO={
    1:"audience",2:"mats",3:"lean",4:"names",5:"bride",6:"stain",
    8:"yogo",9:"forges",11:"hem",12:"mud",13:"risk",14:"proof",15:"eyes",16:"lord",
}
PROOF=((7,"G202",("jokes",)),(10,"G208",("filed","inside")))
ARMS=(
    {1:"shield",2:"demand",3:"alone",4:"end",7:"blood",8:"confined",9:"thanks"},
    {1:"read",2:"protest",3:"regret"},
    {1:"culprit",2:"ripple",3:"ask",4:"night"},
)


def cue(k):
    return code(f'{PREFIX}"{k}");')


def body(room):
    event=room["event"]["#22#"]
    page=event["page"][1]
    guard,=page["cmdblock"]
    assert page["trigger"]==6 and page["reqs"]==guard["reqs"]==[flag("G230",False),flag("G210")]
    inner,=guard["cmdblocks"]
    return inner


def strip(seq):
    seq[:]=[c for c in seq if not c.get("code","").startswith(PREFIX)]
    for c in seq:
        for child in c.get("cmdblocks",[]):strip(child)


def original(room,mid):
    clean=deepcopy(room)
    if mid=="M504":strip(body(clean))
    return clean


def insert(seq,schedule):
    for i,k in sorted(schedule.items(),reverse=True):
        assert seq[i]["cmd"]=="cmd_showmsg" or k=="end"
        seq.insert(i,cue(k))


def stage(maps):
    if "M504" not in maps:return
    old=body(maps["M504"])
    seq=deepcopy(old)
    strip(seq)
    staged=old!=seq
    assert len(seq) in (20,21) and seq[0]["lvar"]=="G230" and seq[0]["rvar"] is True
    assert seq[1]["text"].startswith("The audience hall.") and "Unicorn mats are empty" in seq[2]["text"]
    assert seq[15]["text"].startswith("Hida Kisada has not moved")
    for i,g,names in PROOF:
        node=seq[i]
        assert node["reqs"]==[flag(g)] and node["rtfx"]=="0895f3bed3e7"
        yes,no=node["cmdblocks"]
        assert not no and len(yes)==len(names)
        insert(yes,dict(enumerate(names)))
    choices=seq[17]
    assert choices["reqs"]==[flag("G210"),flag("G208")]
    for group,count in zip(choices["cmdblocks"],(3,2),strict=True):
        menu,=group
        assert menu["cmd"]=="cmd_choices" and not menu["backenable"]
        # Both menus can share action objects in the fresh generator.
        menu["cmdblocks"]=[deepcopy(row) for row in menu["cmdblocks"]]
        for n,(arm,keys) in enumerate(zip(menu["cmdblocks"],ARMS[:count],strict=True),1):
            assert arm[0]["lvar"]=="G211" and arm[0]["rvar"]==n
            if n==1:
                assert arm[4]["code"]=='::Rokugan.soloBegin( "P100");'
                assert arm[5]["cmd"]=="cmd_battle1" and arm[5]["gid"]==15 and arm[5]["losefunc"]==1
                assert arm[6]["code"]=="::Rokugan.soloEnd();"
            insert(arm,keys)
    assert seq[18]["text"].startswith("Night. Objective: follow the grey mud.")
    if len(seq)==21:
        assert seq[19]["lvar"]=="G1227" and seq[19]["rvar"]==231
    assert seq[-1]["dest"]["mapid"]=="M541"
    insert(seq,{**INTRO,18:"end"})
    if staged and seq!=old:raise ValueError("Partial Winter Court inserts")
    old[:]=seq
