"""The morning after Gusai's decision. No change to the save tail or the party."""
from copy import deepcopy
from kudo_staging import code
from lion_challenge import body


def cue(k):
    return code('::Rokugan.fordMorning("'+k+'");')


def original(room):
    old=deepcopy(room)
    b=body(old)
    i=next(j for j,c in enumerate(b)if c==cue("mist"))
    assert b.pop(i)==cue("mist")and b.pop(i)==cue("end")
    arm=b[i]["cmdblocks"][0]
    assert arm.pop(7)==cue("end")and arm.pop(5)==cue("cross")and arm.pop(4)==cue("hold")
    return old


def stage(maps):
    if "M274"not in maps:return
    b=body(maps["M274"])
    if cue("mist")in b:return
    i=next(j for j,c in enumerate(b) if c.get("lvar")=="G561")+1
    assert b[i-2]["text"]=="Dawn. Mist on the water." and b[i]["reqs"][0]["lvar"]=="G556"
    arm=b[i]["cmdblocks"][0]
    assert len(arm)==5 and "P103" in arm[2].values() and arm[3]["lvar"]=="G548" and "white fan"in arm[4]["text"]
    arm[4:]=[cue("hold"),cue("cross"),arm[4],cue("end")]
    b[i:i]=[cue("mist"),cue("end")]
