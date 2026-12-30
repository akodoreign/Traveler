"""The two identical approaches to Chitosa share their action cues."""
from copy import deepcopy
from kudo_staging import code


CUTS=((0,"cross"),(1,"tax"),(2,"seal"),(3,"plain"),(4,"north"),
      (5,"end"),(7,"leave"),(8,"end"))


def cue(k):
    return code('::Rokugan.coveTax("'+k+'");')


def arms(room):
    e=room["event"]
    return e["#85#"]["page"][0]["cmdblock"],e["#1#"]["page"][3]["cmdblock"]


def original(room):
    old=deepcopy(room)
    for a in arms(old):
        for i,k in CUTS:
            assert a.pop(i)==cue(k)
    return old


def stage(maps):
    if "M222" not in maps:return
    raid,repair=arms(maps["M222"])
    if raid[0]==cue("cross"):
        assert raid==repair[:len(raid)]
        return
    assert len(raid)==10 and raid==repair[:10]
    assert raid[2]["name"]=="Kakita Rensei"
    assert raid[4]["rtfx"]=="6d2f3fa21a70"
    assert raid[5]["mapid"]=="M793" and not raid[5]["escape"]
    assert raid[6]["lvar"]=="G1765" and raid[6]["rvar"] is True
    assert raid[7]["text"].startswith("Chitosa and her retainers withdraw.")
    for a in raid,repair:
        for i,k in reversed(CUTS):a.insert(i,cue(k))
