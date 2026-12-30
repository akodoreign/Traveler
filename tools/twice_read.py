"""Both reports are identical between the existing first and final route flags."""
from copy import deepcopy
from kudo_staging import code


BEATS=((1,"past"),(1,"spread"),(2,"twice"),(2,"says"),(3,"answer"),
       (4,"still"),(5,"again"),(6,"my_lord"),(7,"found"),(9,"imperial"),(10,"end"))


def cue(k):
    return code('::Rokugan.twiceRead("'+k+'");')


def body(room,key):
    return room["event"][key]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def original(room):
    old=deepcopy(room)
    for key in ("#15#","#16#"):
        b=body(old,key)
        for i,(j,k)in reversed(list(enumerate(BEATS))):
            assert b.pop(i+j)==cue(k)
        bow=b[8]["cmdblocks"][0]
        assert bow.pop(0)==cue("bow") and bow.pop(1)==cue("uncle")
    return old


def stage(maps):
    if "M514" not in maps:return
    prior=None
    for key,flag in (("#15#","G536"),("#16#","G545")):
        b=body(maps["M514"],key)
        if b[1]==cue("past"):continue
        assert b[0]["lvar"]==flag and b[13]["lvar"]=="G537"
        assert prior is None or prior==b[1:14]
        prior=deepcopy(b[1:14])
        bow=b[8]["cmdblocks"][0]
        assert "at the door" in bow[0]["text"].lower()
        bow.insert(0,cue("bow"))
        bow.insert(2,cue("uncle"))
        for j,k in reversed(BEATS):b.insert(j,cue(k))
