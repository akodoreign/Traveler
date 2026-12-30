"""The sea is due a toast only after the innkeeper has the eighty zeni."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.tideToast("'+k+'");')


def paid(room):
    b=room["event"]["#18#"]["page"][1]["cmdblock"]
    return b[1]["cmdblocks"][0][0]["cmdblocks"][0]


def original(room):
    old=deepcopy(room)
    for tag,a in zip(("honour","patron"),paid(old)[4]["cmdblocks"],strict=True):
        assert a.pop(0)==cue(tag)
        assert a.pop()==cue("end")
    return old


def stage(maps):
    if "M220"not in maps:return
    p=paid(maps["M220"])
    assert p[1]["amount"]==80 and p[2]["lvar"]=="G404" and p[2]["rvar"]==3
    assert 'P101'in p[3]["code"] and p[4]["reqs"][0]["lvar"]=="W"
    for tag,a in zip(("honour","patron"),p[4]["cmdblocks"],strict=True):
        if a[0]==cue(tag):continue
        assert len(a)==1 and "Rensei"in a[0]["text"]
        a.insert(0,cue(tag))
        a.append(cue("end"))
