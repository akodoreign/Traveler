"""Read the same lock at three roadside shrines and the west tower."""
from copy import deepcopy

from kudo_staging import code

VISIT="::Rokugan.jadeCompass("
SHRINES=(("M251",4,"G471","cool"),("M251",3,"G472","colder"),("M250",3,"G473","frost"))
SITES=(*SHRINES,("M242",18,"G474","ice"))


def clean(seq):
    return [c for c in seq if not c.get("code","").startswith(VISIT)]


def original(room,mid):
    out=deepcopy(room)
    for target,id,_,_ in SITES:
        if target!=mid:continue
        pages=out["event"][f"#{id}#"]["page"]
        for page in pages[1:2 if mid=="M242" else 3]:
            page["cmdblock"]=clean(page["cmdblock"])
    return out


def stage(maps):
    for mid,id,flag,key in SITES:
        if mid not in maps:continue
        tower=mid=="M242"
        pages=maps[mid]["event"][f"#{id}#"]["page"]
        for i,page in enumerate(pages[1:2 if tower else 3],1):
            seq=clean(page["cmdblock"])
            assert seq[2]["lvar"]==flag and seq[2]["rvar"] is True
            if tower:
                assert seq[0]["text"].startswith("Shizue faces the west tower")
                assert seq[3]["name"]=="Akodo Ijako"
                marks=((0,"tower"),(1,key),(3,"tonight"),(4,"end"))
            else:
                assert seq[0]["text"].endswith("Out come the Jade Chains.")
                marks=((0,"lion" if i==1 else "phoenix"),(1,key),(2,"end"))
            before=list(seq)
            for n,beat in reversed(marks):
                seq.insert(n,code(f'{VISIT}"{beat}");'))
            assert page["cmdblock"] in (seq,before)
            page["cmdblock"]=seq
