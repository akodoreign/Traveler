"""Only the original paint and surrender narrations, after the roster/truce exits."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.whiteSash("'+k+'");')


def branch(room):
    return room["event"]["#5#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


def arms(room):
    a=branch(room)
    i,=[j for j,c in enumerate(a)if c.get("lvar")=="G400"]
    return ((a[1]["cmdblocks"][0],3,"ink"),(a,i+1,"taken"))


def original(room):
    old=deepcopy(room)
    for a,i,k in arms(old):
        assert a.pop(i)==cue(k)
        assert a.pop(i+1)==cue("end")
    return old


def stage(maps):
    if "M227"not in maps:return
    for a,i,k in arms(maps["M227"]):
        if a[i]==cue(k):continue
        if k=="ink":assert "painting a charm" in a[i]["text"]
        else:
            assert "sheathes his sword" in a[i]["text"]
            assert a[i+1]["lvar"]=="G401"
        a.insert(i+1,cue("end"))
        a.insert(i,cue(k))
