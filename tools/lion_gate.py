"""The Phoenix at Hiruto's gate, from either chapter. Preserve both loan rules."""
from copy import deepcopy
from kudo_staging import code

PORTAL = "::Rokugan.lionGate("
COUNCIL = "::Rokugan.lionHall("
LION = ("banners", "prince", "accuse", "invite", "magistrate", "accept", "end")
PHOENIX = ("arrival", "quiet", "tower", "go", "steps", "introduction", "reason", "stone", "end")
HALL = ("family", "casework", "refusal", "interrupt", "truth", "uncle", "war", "rare", "end")


def block(room, event):
    return room["event"][f"#{event}#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def original(room, mid):
    before=deepcopy(room)
    if mid=="M242":
        for event in (12,20):
            b=block(before,event)
            b[:]=[c for c in b if not c.get("code","").startswith((PORTAL,COUNCIL))]
    return before


def stage(maps):
    if "M242" not in maps:
        return
    room=maps["M242"]
    before=original(room,"M242")
    after=deepcopy(before)
    lion,phoenix=block(after,12),block(after,20)
    assert len(lion)==20 and lion[0]["lvar"]=="G446" and lion[15]["lvar"]=="G444"
    assert "banners" in lion[1]["text"] and "three times" in lion[16]["text"]
    assert lion[17]["code"]=='::Rokugan.crossJoin( "P104");'
    assert len(phoenix)==13 and phoenix[0]["lvar"]=="G600" and "steps down" in phoenix[5]["text"]
    assert phoenix[6]["act"]=="rei" and phoenix[7]["act"]=="scratch"
    assert phoenix[9]["code"]=='::Rokugan.crossJoin( "P103");'
    for commands, start, prefix, cues in (
        (lion,16,PORTAL,("scroll","end")),
        (lion,7,COUNCIL,HALL),
        (lion,1,PORTAL,LION),
        (phoenix,1,PORTAL,PHOENIX),
    ):
        for n,key in reversed(list(enumerate(cues,start))):
            commands.insert(n,code(f'{prefix}"{key}");'))
    assert room in (before,after)
    for i in ("#12#","#20#"):
        room["event"][i]=after["event"][i]
