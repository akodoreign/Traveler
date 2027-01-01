"""The two camps at night. Keep the hour cue, departure and G380 in place."""
from copy import deepcopy
from kudo_staging import code

LINE=("Night. Shadows move between the tents. A figure in white silk slips into one Crane general's tent"
      " - then another - then a third. Later, a black ponytail ducks into a Crab tent.")
DRAW=code('::Rokugan.campShadows("draw");')
END=code('::Rokugan.campShadows("end");')


def opening(room):
    page,=room["event"]["#4#"]["page"]
    guard,=page["cmdblock"]
    assert guard["reqs"]==[dict(lvar=k,op="==",rvar=v) for k,v in (
        ("G380",False),("G352",True),("G354",False),("G355",False),
        ("G356",0),("G357",False),("G358",False))]
    arm,=guard["cmdblocks"]
    assert '"P101"' in arm[0]["code"] and arm[1]["cmdblocks"][0]==[dict(cmd="cmd_ret")]
    assert arm[-2]["reqs"]==[dict(lvar="G353",op="==",rvar=1)]
    assert arm[-1]==dict(cmd="cmd_compute",lvar="G380",op="=",rvar=True)
    return arm


def apply(room,active):
    arm=opening(room)
    line=next(c for c in arm if c.get("text")==LINE)
    before=[line]
    after=[DRAW,line,END]
    if arm[3:-2] not in (before,after):
        raise ValueError("Unexpected conference entrance")
    arm[3:-2]=deepcopy(after if active else before)


def stage(maps):
    if "M214" in maps:apply(maps["M214"],True)


def original(room,mid):
    before=deepcopy(room)
    if mid=="M214":apply(before,False)
    return before
