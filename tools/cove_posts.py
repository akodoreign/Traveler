"""Only the accepted answer owns the ascent at the old lookout."""
from copy import deepcopy
from kudo_staging import code


def cue(k):
    return code('::Rokugan.covePosts("'+k+'");')


def arm(room):
    return room["event"]["#5#"]["page"][0]["cmdblock"][1]["cmdblocks"][0]


def stage(maps):
    if "M222" not in maps:return
    a=arm(maps["M222"])
    if a[0]==cue("climb"):return
    assert len(a)==5 and a[0]["reqs"]==[dict(lvar="G1321",op="==",rvar=True)]
    assert (a[1]["itemid"],a[1]["num"],a[4]["lvar"])==("I272",2,"G408")
    assert "searchpush" in a[3]["code"]
    for i,k in ((3,"end"),(1,"down"),(1,"stash"),(0,"climb")):
        a.insert(i,cue(k))


def original(room):
    out=deepcopy(room)
    a=arm(out)
    for i,k in ((0,"climb"),(1,"stash"),(1,"down"),(3,"end")):
        assert a.pop(i)==cue(k)
    return out
