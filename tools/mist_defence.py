"""Two advances on the same ford. The soldiers yield only in the actual fights."""
from copy import deepcopy
from kudo_staging import code

BEATS={5:((1,"roar"),(1,"advance"),(2,"line"),(3,"barrier"),(4,"ours"),(5,"end")),
       6:((1,"riders"),(2,"hold"),(3,"end"))}


def cue(k):
    return code('::Rokugan.mistDefence("'+k+'");')


def body(room,n):
    return room["event"][f"#{n}#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


def original(room):
    old=deepcopy(room)
    for n,marks in BEATS.items():
        b=body(old,n)
        for i,(j,k)in reversed(list(enumerate(marks))):
            assert b.pop(i+j)==cue(k)
    return old


def stage(maps):
    if "M276"not in maps:return
    for n,marks in BEATS.items():
        b=body(maps["M276"],n)
        if b[1]==cue(marks[0][1]):continue
        assert b[0]["lvar"]=="G"+str(n+557)
        assert ("Matsu vanguard"if n==5 else "riders out of the mist")in b[1]["text"]
        for j,k in reversed(marks):b.insert(j,cue(k))
