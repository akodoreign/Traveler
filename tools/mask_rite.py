"""The first three Akodo clues. All seven shared clue counters belong to gen_maps."""
from copy import deepcopy
from kudo_staging import code

ALTAR="::Rokugan.maskRite("
BATH="::Rokugan.trueJade("
WATCH="::Rokugan.barrelWatch("
VISITS={"M242":(13,14,16), "M243":(5,6)}


def page(room,i):
    return room["event"][f"#{i}#"]["page"][1]["cmdblock"]


def original(room,mid):
    base=deepcopy(room)
    def strip(cmds):
        cmds[:]=[c for c in cmds if not c.get("code","").startswith((ALTAR,BATH,WATCH))]
        for c in cmds:
            for arm in c.get("cmdblocks",[]):
                strip(arm)
    for i in VISITS.get(mid,()):
        strip(page(base,i))
    return base


def calls(cmds,who,*beats):
    for index,key in reversed(beats):
        cmds.insert(index,code(f'{who}"{key}");'))


def chapel(room):
    greeting=page(room,5)[0]["cmdblocks"][0]
    assert greeting[0]["lvar"]=="G464" and "kneels" in greeting[1]["text"]
    assert greeting[7]["lvar"]=="G456" and greeting[8]["rvar"]==8
    assert greeting[12]["rvar"]==40
    calls(greeting,ALTAR,(1,"kneel"),(2,"home"),(3,"stranger"),(4,"morning"),
          (5,"cousin"),(6,"rise"),(7,"together"),(7,"end"))
    answer=page(room,6)[1]
    assert answer["text0"]=="Ijako: Mask Rite." and answer["text1"]=="Leave it."
    found=answer["cmdblocks"][0]
    assert "lowers her mask" in found[0]["text"] and found[1]["name"]=="Isawa Hoju"
    assert found[3]["cmdblocks"][0][0]["lvar"]=="G447"
    calls(found,ALTAR,(0,"lower"),(1,"master"),(2,"bound"),(3,"quiet"),(3,"end"))


def court(room):
    bath=page(room,13)
    assert "duckboards" in bath[0]["text"] and bath[1]["itemid"]=="I150"
    assert bath[4]["cmdblocks"][0][0]["lvar"]=="G449"
    calls(bath,BATH,(0,"boards"),(1,"recovered"),(3,"clean"),(4,"end"))
    wait=page(room,14)[1]["cmdblocks"][0]
    assert wait[4]["lvar"]=="G458" and wait[-1]["cmd"]=="cmd_screenfxoff"
    assert len(wait)==7 or (len(wait)==8 and wait[5].get("code")==
        'if(::Rokugan.clock.name()!="Ox")::Rokugan.waitForSceneHour(2.);' and wait[6]["rtKeepClock"])
    calls(wait,WATCH,(len(wait),"watch"),(len(wait),"end"))
    spirit=page(room,16)
    rite=spirit[1]["cmdblocks"][0][0]["cmdblocks"][0]
    assert "No face." in rite[0]["text"] and rite[2]["lvar"]=="G458"
    assert rite[3]["cmdblocks"][0][0]["lvar"]=="G448"
    calls(rite,WATCH,(0,"rite"),(1,"water"),(1,"face"),(2,"end"))
    calls(spirit,WATCH,(0,"voice"),(1,"end"))


def stage(maps):
    for mid,build in (("M242",court),("M243",chapel)):
        if mid not in maps:continue
        current=maps[mid]
        source=original(current,mid)
        new=deepcopy(source)
        build(new)
        assert current in (source,new)
        for i in VISITS[mid]:
            page(current,i)[:]=page(new,i)
