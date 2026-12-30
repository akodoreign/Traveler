"""The helm on the Crane ship, only on the first voyage in the shoals."""
from copy import deepcopy

from kudo_staging import code, either, flag, wait

ONCE=[flag("G392",False),flag("G1760",False)]


def beat(tag,ms=0):
    body=[code(f'::Rokugan.firstSwell("{tag}");')]
    if ms:body.append(wait(ms))
    return body


def launch():
    return either(deepcopy(ONCE),beat("helm",1510)+beat("wave",1899)+beat("seam",1703)
                  +beat("shallows",1164)+beat("end"))


def take(events):
    page,=events["#3#"]["page"]
    welcome,choose=page["cmdblock"]
    assert choose["cmd"]=="cmd_choices" and "The helm." in welcome["text"]
    yes,no=choose["cmdblocks"]
    assert no==[]
    return yes


def original(events):
    result=deepcopy(events)
    yes=take(result)
    if yes[0]==launch():yes.pop(0)
    return result


def stage(maps):
    if "M221" not in maps:
        return
    yes=take(maps["M221"]["event"])
    if yes[0]==launch():
        return
    assert [c["cmd"]for c in yes]==["cmd_screenfxon","cmd_wait","cmd_screenfxon","cmd_wait","cmd_if"]
    assert yes[-1]["reqs"]==[flag("G392")]
    chart,shoal=yes[-1]["cmdblocks"]
    assert len(chart)==5 and len(shoal)==6
    assert shoal[0]["reqs"]==[flag("G1760",False)]
    yes.insert(0,launch())
