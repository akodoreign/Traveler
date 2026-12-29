"""Kakita's commission, the offer of a second ship and the first sea legs."""
from copy import deepcopy
from crane_camp import CLEAR
from kudo_staging import code, flag, wait, setv

SERIES="::Rokugan.boardingBeat("


def beat(key,ms=0):
    step=code(SERIES+'"'+key+'");')
    return [step,wait(ms)] if ms else [step]


def _at(cmds,begin):
    i,=(n for n,c in enumerate(cmds) if c.get("text","").startswith(begin))
    return i


def office(desk):
    body=desk["page"][1]["cmdblock"]
    if body[0]==CLEAR:
        return
    choice=body[-1]
    assert choice["text0"]=="Go in." and not choice["cmdblocks"][1]
    yes=choice["cmdblocks"][0]
    ship=_at(yes,"A ship. A crew.")
    turn=_at(yes,"You are a captain now.")
    rival=_at(yes,"One more thing.")
    order=_at(yes,"The pirate captain's head.")
    assert order<ship<turn<rival<yes.index(setv("G385"))
    # Keep the original ship travel heading and all its dependent guest,
    # save and objective commands contiguous. The save tail may be resumed
    # without entering the service room again.
    yes[:rival]=[
        *beat("commission",895), *yes[:order], *beat("price",525), *yes[order:ship],
        *beat("crew",1535), *yes[ship:turn], *beat("captain",738), *yes[turn:rival],
        *beat("rival",452),
    ]
    yes.insert(yes.index(setv("G385")),beat("end")[0])
    body[:1]=[CLEAR,*beat("invite"),body[0],*beat("end")]


def bargain(lord):
    body=lord["page"][0]["cmdblock"]
    if body[0]==beat("barge")[0]:
        return
    choice,=(c for c in body if c["cmd"]=="cmd_choices")
    assert choice["text0"]=="Ally with him." and choice["text1"]=="Go alone."
    i=body.index(choice)
    assert body[i+1]==CLEAR and body[i+2]==setv("G388") and body[i+3]==setv("G389")
    ally,alone=choice["cmdblocks"]
    assert ally[0]==setv("G387")
    ally[1:1]=beat("ally",238)
    alone[:0]=beat("alone",360)
    assert "marks the sea chart" in body[i+4]["text"]
    body[:i+5]=[
        *beat("barge",216), body[0], *beat("terms",86),
        *body[1:i+4], *beat("chart",278), body[i+4], *beat("end"),
    ]


def deck(first):
    p=first["page"][1]
    event,=p["cmdblock"]
    if flag("G1321") in p["reqs"]:
        assert event["reqs"]==p["reqs"]
        return
    assert event["reqs"]==p["reqs"] and p["trigger"]==6
    p["reqs"]=[*p["reqs"],flag("G1321")]
    event["reqs"]=deepcopy(p["reqs"])
    seq=event["cmdblocks"][0]
    assert seq[0]==setv("G386") and seq[-1]["text"].startswith("Mostly the bits underneath")
    ask=_at(seq,"Is it supposed to")
    seq[1:]=[
        *beat("rail",1590),*seq[1:ask],*beat("roll",985),seq[ask],
        *beat("sea",680),seq[ask+1],*beat("all",661),seq[ask+2],
        *beat("mostly",539),seq[ask+3],*beat("end"),
    ]


def stage(maps):
    if "M220" in maps:
        e=maps["M220"]["event"]
        office(e["#2#"])
        bargain(e["#8#"])
    if "M221" in maps:
        deck(maps["M221"]["event"]["#1#"])


def original(room,number):
    e=deepcopy(room[f"#{number}#"])
    def strip(seq):
        clean=[]
        for c in seq:
            if c.get("code","").startswith(SERIES) or c["cmd"]=="cmd_wait":
                continue
            if c.get("cmdblocks"):
                c["cmdblocks"]=[strip(b) for b in c["cmdblocks"]]
            clean.append(c)
        return clean
    p=e["page"][int(number!=8)]
    body=p["cmdblock"]
    if number==1:
        p["reqs"].remove(flag("G1321"))
        body[0]["reqs"].remove(flag("G1321"))
    elif number==2:
        assert body.pop(0)==CLEAR
    p["cmdblock"]=strip(body)
    return e
