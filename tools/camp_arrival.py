"""Original chapter, roster checks, rest prompt and dusk transfer stay together."""
from copy import deepcopy
from kudo_staging import code

BEATS=((4,"river"),(5,"bank"),(6,"pace"),(6,"edge"),(6,"calm"),(7,"banner"),
       (8,"memory"),(10,"sit"),(11,"peace"),(12,"letters"),(13,"smile"),(14,"end"))


def cue(k):
    return code('::Rokugan.campArrival("'+k+'");')


def body(room):
    return room["event"]["#17#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def original(room):
    result=deepcopy(room)
    b=body(result)
    for i,(j,k)in reversed(list(enumerate(BEATS))):
        assert b.pop(i+j)==cue(k)
    counsel=b[9]["cmdblocks"][0]
    assert counsel.pop(0)==cue("counsel") and counsel.pop(1)==cue("think")
    return result


def stage(maps):
    if "M273" not in maps:return
    b=body(maps["M273"])
    if b[4]==cue("river"):return
    assert b[0]["lvar"]=="G580" and b[14]["lvar"]=="G547"
    assert "Rokuro" in b[5]["text"] and "muted silk" in b[10]["text"]
    counsel=b[9]["cmdblocks"][0]
    assert counsel[2]["lvar"]=="G548"
    counsel.insert(0,cue("counsel"))
    counsel.insert(2,cue("think"))
    for j,k in reversed(BEATS):b.insert(j,cue(k))
