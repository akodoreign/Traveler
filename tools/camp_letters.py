"""The two witnesses and their two party-backed events share one conclusion."""
from copy import deepcopy
from kudo_staging import code

SITES=(16,17,107,108)
BEATS=((0,"pass"),(2,"lies"),(4,"swap"),(5,"hands"),(6,"both"),(7,"turn"),
       (8,"sent"),(9,"wrong"),(10,"cross"),(11,"end"))


def cue(k):
    return code('::Rokugan.campLetters("'+k+'");')


def arms(room):
    for i in SITES:
        for page in room["event"][f"#{i}#"]["page"]:
            branch=page["cmdblock"][-1]
            assert [x["lvar"]for x in branch["reqs"]]==["G552","G553","G555"]
            yield branch["cmdblocks"][0]


def original(room):
    result=deepcopy(room)
    for b in arms(result):
        for i,(j,k)in reversed(list(enumerate(BEATS))):
            assert b.pop(i+j)==cue(k)
        assert b[1]["cmdblocks"][0].pop(0)==cue("squid")
    return result


def stage(maps):
    if "M274" not in maps:return
    prior=None
    for b in arms(maps["M274"]):
        if b[0]==cue("pass"):continue
        assert prior is None or b==prior
        prior=deepcopy(b)
        assert "lantern-light" in b[0]["text"] and b[11]["lvar"]=="G555"
        assert b[1]["reqs"][0]["lvar"]=="G391" and "sash" in b[1]["cmdblocks"][0][0]["text"]
        b[1]["cmdblocks"][0].insert(0,cue("squid"))
        for i,k in reversed(BEATS):b.insert(i,cue(k))
