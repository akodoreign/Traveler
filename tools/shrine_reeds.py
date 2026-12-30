"""The prayer at the camp shrine, independent of the two arriving messengers."""
from copy import deepcopy
from kudo_staging import code

BEATS=((0,"lap"),(1,"sleep"),(2,"old"),(3,"want"),(4,"drowned"),(5,"play"),(6,"laughed"),
       (7,"ask"),(8,"well"),(9,"sit"),(10,"quiet"),(10,"silence"),(11,"long"),
       (12,"dawn"),(13,"answer"),(14,"mask"),(15,"night"),(16,"morning"),(17,"end"))


def cue(k):
    return code('::Rokugan.shrineReeds("'+k+'");')


def body(room):
    return room["event"]["#27#"]["page"][0]["cmdblock"]


def original(room):
    result=deepcopy(room)
    b=body(result)
    for i,(j,k)in reversed(list(enumerate(BEATS))):
        assert b.pop(i+j)==cue(k)
    return result


def stage(maps):
    if "M274" not in maps:return
    b=body(maps["M274"])
    if b[0]==cue("lap"):return
    assert b[17]["lvar"]=="G1674" and "mask in her lap" in b[0]["text"]
    assert "sits down" in b[9]["text"] and "puts her mask back" in b[14]["text"]
    for j,k in reversed(BEATS):b.insert(j,cue(k))
