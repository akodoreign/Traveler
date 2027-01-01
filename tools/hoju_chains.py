"""Kamatori’s sunset and Hoju's unfinished history on the Lion visit only."""
from copy import deepcopy

from kudo_staging import code

SITE="#10#"
PREFIX="::Rokugan.hojuChains("
VISIT=("walk","page","kaiki","old","bind","boy","box","lock","end")


def remove(seq):
    seq[:]=[c for c in seq if not c.get("code","").startswith(PREFIX)]
    for c in seq:
        for arm in c.get("cmdblocks",()):remove(arm)


def original(room,mid):
    raw=deepcopy(room)
    if mid=="M253":remove(raw["event"][SITE]["page"][1]["cmdblock"])
    return raw


def insert(seq,marks):
    for i,k in reversed(marks):seq.insert(i,code(f'{PREFIX}"{k}");'))


def stage(maps):
    if "M253" not in maps:return
    page=maps["M253"]["event"][SITE]["page"][1]
    src=page["cmdblock"]
    before=deepcopy(src)
    remove(before)
    now=deepcopy(before)
    begin,=now
    assert begin["cmd"]=="cmd_if" and begin["reqs"]==page["reqs"]
    body,=begin["cmdblocks"]
    assert body[0]["lvar"]=="G479" and body[1]["text"].startswith("Shiro no Kamatori.")
    assert body[2]["code"]=='W = !!::rpgstat.members.find( @( v) v && v["dataid"] == "P104");'
    assert body[3]["reqs"]==[dict(lvar="W",op="==",rvar=True)]
    home,meet=body[3]["cmdblocks"]
    assert [c.get("emo") for c in home]==["worried","neutral","neutral"]
    assert len(meet)==1 and meet[0]["text"].startswith("A nervous young Isawa acolyte")
    assert body[6]["text"].startswith("Iuchiban:") and body[9]["text"].startswith("In the chest:")
    assert body[10]["itemid"]=="I152" and body[12]["lvar"]=="G470"
    insert(home,list(enumerate(("home","ask","tea"))))
    insert(meet,[(0,"meet"),(1,"fetch")])
    # Preserve the immediate party test → W branch, and release before
    # the single grant, journal work, shrine instructions and save choice.
    insert(body,[(1,"sun"),(4,VISIT[0]),*enumerate(VISIT[1:7],4),(10,VISIT[7]),(10,VISIT[8])])
    assert src in (before,now)
    page["cmdblock"]=now
