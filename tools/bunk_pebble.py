"""The brothers' two watches, preserving custody and the conditional jade return."""
from copy import deepcopy
from kudo_staging import code

VISIT="::Rokugan.bunkPebble("
CUSTODY="::Rokugan.custody("
BEFORE=["bunk","dream","give","no","hands","wound","back","end"]
AFTER=["morning","open","fear","gone","hear","since","cut","green"]
REST=["knife","spear","go","bowl","play","always","end"]


def cleanup(seq):
    out=[]
    for c in seq:
        if c.get("code","").startswith((VISIT,CUSTODY)):continue
        for arm in c.get("cmdblocks",[]):arm[:]=cleanup(arm)
        out.append(c)
    return out


def original(room,mid):
    result=deepcopy(room)
    if mid=="M245":
        for i in (1,3):
            page=result["event"]["#4#"]["page"][i]
            page["cmdblock"]=cleanup(page["cmdblock"])
    return result


def insert(seq,steps,owner):
    for i,k in reversed(steps):
        seq.insert(i,code(f'{owner}"{k}");'))


def stage(maps):
    if "M245" not in maps:return
    src=maps["M245"]["event"]["#4#"]["page"]
    a=cleanup(deepcopy(src[1]["cmdblock"]))
    b=cleanup(deepcopy(src[3]["cmdblock"]))
    old1,old3=map(deepcopy,(a,b))
    assert a[0]["text"].startswith("Akodo Hojiki sits on his bunk")
    assert a[7]["cmd"]=="cmd_choices" and a[10]["text"].startswith("Lord Hiruto grants")
    chains,guard=a[7]["cmdblocks"]
    assert chains[0]["lvar"]=="G469"
    insert(chains,list(enumerate(("summon","chains","end"),1)),CUSTODY)
    insert(guard,list(enumerate(("guard","smile","end"))),CUSTODY)
    insert(a,list(enumerate(("truce","east","end"),10)),CUSTODY)
    insert(a,list(enumerate(BEFORE)),VISIT)
    assert b[0]["text"].startswith("The barracks, the morning")
    real,plain=b[8]["cmdblocks"]
    assert real[4]["itemid"]=="I150" and real[4]["num"]==1
    assert b[15]["lvar"]=="G1668"
    insert(real,list(enumerate(("swap","yours","cold","jade"))),VISIT)
    insert(plain,[(0,"keep")],VISIT)
    insert(b,list(enumerate(AFTER))+list(enumerate(REST,9)),VISIT)
    for n,before,now in ((1,old1,a),(3,old3,b)):
        assert src[n]["cmdblock"] in (before,now)
        src[n]["cmdblock"]=now
