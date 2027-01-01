"""Stage both riders on the Plains of Thunder without taking ownership of X171."""
from copy import deepcopy
from kudo_staging import code

PREFIX = "::Rokugan.motoHome("


def body(room):
    return room["event"]["#11#"]["page"][0]["cmdblock"]


def strip(seq):
    seq[:] = [c for c in seq if not c.get("code","").startswith(PREFIX)]
    for c in seq:
        for arm in c.get("cmdblocks", ()):
            strip(arm)


def original(room,mid):
    room = deepcopy(room)
    if mid == "M444":
        strip(body(room))
    return room


def stage(maps):
    if "M444" not in maps:
        return
    target = body(maps["M444"])
    old = deepcopy(target)
    strip(old)
    seq = deepcopy(old)
    assert len(seq)==8 and "white death-paint" in seq[0]["text"]
    assert seq[-1]["text0"]=="Ride out with him." and seq[-1]["text1"]=="Not yet."
    ride,stay = seq[-1]["cmdblocks"]
    assert [v["lvar"] for v in ride[:3]]==["G1618","G507","G232"]
    assert ride[4]["gid"]==171 and ride[4]["losefunc"]==1
    assert ride[5]["reqs"]==[dict(lvar="RESULT",op="==",rvar=1)]
    win,loss = ride[5]["cmdblocks"]
    assert win[6]["lvar"]=="G1214" and len(loss)==len(stay)==1
    def beats(block,i,*keys):
        for j,key in reversed(list(enumerate(keys,i))):
            block.insert(j,code(f'{PREFIX}"{key}");'))
    # The prompt always releases its camera first. Not yet stays entirely
    # unmodified. Retry is an ordinary fresh Check of the original event.
    beats(seq,0,"watch","reflection","white","pause","four","approach","saddle","end")
    beats(ride,3,"ride","end")
    beats(win,0,"smoke","home","natsuko","smile","reason","wipe","end")
    beats(loss,0,"again","end")
    assert target in (old,seq)
    target[:] = seq
