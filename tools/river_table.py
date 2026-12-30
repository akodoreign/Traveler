"""Letters at the ford. Capture and release either guest only on the original party commands."""
from copy import deepcopy
from kudo_staging import code
import hunger_breaks as duel

TOP=((11,"letters"),(12,"crane"),(13,"lord"),(14,"end"),(20,"dispatch"),(21,"end"),
     (22,"recall"),(23,"smile"),(24,"part"),(25,"end"))
BRANCHES={14:((0,"lid"),(1,"end")),16:((0,"evidence"),(1,"phoenix"),(3,"peace"),(4,"end")),
          19:((0,"farewell"),(1,"end"))}
OFFSET=len(duel.STEPS)


def cue(k):
    return code('::Rokugan.riverTable("'+k+'");')


def insert(b,positions,reverse,off=0):
    for i,(j,k)in reversed(list(enumerate(positions))):
        if reverse:assert b.pop(off+j+i)==cue(k)
        else:b.insert(off+j,cue(k))


def original(room):
    old=deepcopy(room)
    b=duel.body(old)
    insert(b,TOP,True,OFFSET)
    for i,pos in BRANCHES.items():insert(b[OFFSET+i]["cmdblocks"][0],pos,True)
    return old


def stage(maps):
    if "M276"not in maps:return
    b=duel.body(maps["M276"])
    if b[OFFSET+11]==cue("letters"):return
    assert b[OFFSET+9]["name"]=="Akodo Shizue" and "armies stand down"in b[OFFSET+11]["text"]
    assert b[OFFSET+25]["lvar"]=="G568"
    for i,pos in BRANCHES.items():insert(b[OFFSET+i]["cmdblocks"][0],pos,False)
    insert(b,TOP,False,OFFSET)
