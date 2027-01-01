"""Imuro points out the rice. Only the neighbouring itemchest awards it."""
from copy import deepcopy

from kudo_staging import code, either, flag, msg


INTRO="The village granary. Imuro has left the lid off a crate of rice balls."
OFFER="Take them. You'll need them more than the Lion tax-man."
EMPTY="Four round dents in the straw. You've already taken Imuro's rice balls."
READ=code('W = !::rpgstage.getEvent(9).evar["A"];')


def cue(key):
    return code(f'::Rokugan.granaryGift("{key}");')


def transform(room, on):
    village=room["event"]
    box=village["#9#"]
    assert (box["role"],box["itemid"],box["num"])==("itemchest","I100",4)
    sign,=village["#10#"]["page"]
    assert sign["trigger"]==1 and not sign["reqs"]
    rows=sign["cmdblock"]
    if rows[0]==READ:
        prior=rows[1]["cmdblocks"][0][1:]
    else:
        prior=rows[:]
    # apply_dialog_fixes supplies the narration on the first clean build.
    assert len(prior) in (1,2)
    if len(prior)==2:
        assert prior[0]["text"]==INTRO and not prior[0]["name"]
    assert prior[-1]["text"]==OFFER and prior[-1]["name"]=="Imuro"
    staged=[READ,either([flag("W")],[cue("offer"),*prior],[cue("empty"),msg(EMPTY)]),cue("end")]
    assert rows in (prior,staged)
    rows[:]=staged if on else prior


def stage(maps):
    if "M205" in maps:
        transform(maps["M205"],True)


def original(room,mid):
    old=deepcopy(room)
    if mid=="M205":
        transform(old,False)
    return old
