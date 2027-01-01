"""An offering on the center step, separate from the crew's paper boat."""
from copy import deepcopy

from kudo_staging import code
from shrine_gate import plain

PREFIX="::Rokugan.suitenguStep("


def cue(key):
    return code(f'{PREFIX}"{key}");')


def body(room):
    return room["event"]["#26#"]["page"][0]["cmdblock"]


def original(room,mid):
    room=deepcopy(room)
    if mid=="M220":
        plain(body(room),PREFIX)
    return room


def stage(maps):
    if "M220" not in maps:return
    room=maps["M220"]
    current=body(room)
    old=body(original(room,"M220"))
    intro,menu=deepcopy(old)
    assert intro["text"].startswith("Suitengu's shrine. Rope, shells and a paper boat")
    pray,meditate,leave=menu["cmdblocks"]
    assert not leave and menu["text2"]=="Leave."
    assert pray[0]["code"]=="W = ::Rokugan.cleanseTaint();"
    assert pray[1]["reqs"]==[dict(lvar="W",op=">=",rvar=1)]
    assert meditate[0]["cmd"]=="cmd_hpmp" and meditate[0]["pid"]=="MP"
    assert '"P101"' in meditate[1]["code"]
    assert meditate[2]["reqs"]==[dict(lvar="W",op="==",rvar=True)]
    # Keep each W assignment immediately next to its consuming branch.
    for result,keys in ((pray[1],("cloud","clear")),(meditate[2],("rensei","guest"))):
        for seq,key in zip(result["cmdblocks"],keys,strict=True):
            line,=seq
            assert line["cmd"]=="cmd_showmsg"
            if key=="rensei":assert line["text"].startswith("Rensei kneels")
            if key=="guest":assert line["text"].startswith("You kneel")
            seq[:]=[cue(key),line,cue("end")]
    updated=[cue("offer"),intro,cue("end"),menu]
    if current not in (old,updated):
        raise ValueError("Partial Suitengu offering on M220 #26")
    current[:]=updated
