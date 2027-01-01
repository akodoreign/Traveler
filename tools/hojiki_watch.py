"""Follow Hojiki and his existing reply while Kamasari holds him under guard."""
from copy import deepcopy

MID="M245"
WING="M246"
CELL="#82#"
# Haruki's earlier visit can already have set G481 (host) and G484 (binding).
# G487 is the Lion gathering in the hall. Also honor completed/bedside saves.
AWAY={"G468":True,"G469":True,"G487":False,"G486":False,"G1668":False}
LINE="Whatever you find, Shizue-sama. I'd rather know."


def req(k,v):
    return {"lvar":k,"op":"==","rvar":v}


def away():
    return [req(k,v) for k,v in AWAY.items()]


def home():
    # RPGSystem.getvar evaluates a tab-prefixed condition. Use the exact
    # complement without a saved flag, a new page, or a duplicate line.
    predicate=" && ".join(("" if v else "!")+"::rpgvar."+k for k,v in AWAY.items())
    return req("\treturn "+predicate+";",False)


def original(room,mid):
    raw=deepcopy(room)
    events=raw["event"]
    if mid==MID:
        prop=events["#3#"]["page"][0]
        pages=events["#4#"]["page"]
        if prop["reqs"]==[home()]:
            assert pages[0]["reqs"]==[req("G468",False)]
            assert pages[2]["reqs"]==[req("G468",True),home()]
            prop["reqs"]=pages[0]["reqs"]=None
            pages[2]["reqs"].pop()
    elif mid==WING and CELL in events:
        entry=events[CELL]
        assert entry["mdlid"]=="EP556" and entry["page"][0]["reqs"]==away()
        assert entry["page"][0]["cmdblock"][0]["text"]==LINE
        del events[CELL]
    return raw


def stage(maps):
    if MID not in maps and WING not in maps:return
    barracks=maps[MID]
    wing=maps[WING]
    a=original(barracks,MID)
    b=original(wing,WING)
    prop=a["event"]["#3#"]
    marker=a["event"]["#4#"]
    pages=marker["page"]
    assert prop["mdlid"]=="EP556" and prop["page"][0]["reqs"] is None
    assert len(pages)==5 and pages[0]["reqs"] is None
    assert pages[1]["reqs"]==[req("G463",True),req("G468",False)]
    reply=deepcopy(pages[2])
    msg,=reply["cmdblock"]
    assert msg["name"]=="Akodo Hojiki" and msg["text"]==LINE
    assert reply["reqs"]==[req("G468",True)]
    assert pages[3]["reqs"]==[req("G486",True),req("G481",True),req("G585",False)]
    assert pages[4]["reqs"]==[req("G1668",True)]
    # No empty invisible trigger left beside the old bed.
    prop["page"][0]["reqs"]=[home()]
    pages[0]["reqs"]=[req("G468",False)]
    pages[2]["reqs"].append(home())
    # The 72 optional followers occupy #10 through #81. Keep their numbers.
    reply["reqs"]=away()
    guest=deepcopy(b["event"]["#3#"])
    guest.update(name="*custom-82",mdlid="EP556",pos=[29,2,18,2],page=[reply])
    b["event"][CELL]=guest
    assert barracks in (a,original(a,MID)) and wing in (b,original(b,WING))
    barracks["event"].update({"#3#":prop,"#4#":marker})
    wing["event"][CELL]=guest
