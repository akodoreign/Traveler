"""The seam stays under the original donation, tide change and two sail choices."""
from copy import deepcopy
from kudo_staging import code

CUTS=((0,"materials"),(1,"end"),(10,"test"),(11,"end"))


def cue(k):
    return code('::Rokugan.coveSeam("'+k+'");')


def tails(room):
    for p in room["event"]["#1#"]["page"][3:5]:
        a=p["cmdblock"]
        i=next(j for j,c in enumerate(a)if c.get("text","").startswith("Cedar for the seam,"))
        if i and a[i-1]==cue("materials"):i-=1
        yield a,i


def original(room):
    old=deepcopy(room)
    for a,i in tails(old):
        for j,k in CUTS:
            assert a.pop(i+j)==cue(k)
    return old


def stage(maps):
    if "M222" not in maps:return
    for a,i in tails(maps["M222"]):
        if a[i]==cue("materials"):continue
        assert [c["itemid"] for c in a[i+1:i+4]]==["I575","I576","I577"]
        assert a[i+9]["time"]==900
        assert a[i+10]["text"].startswith("The shipwright tests the last seam")
        assert a[i+11]["lvar"]=="G392"
        for j,k in reversed(CUTS):a.insert(i+j,cue(k))
