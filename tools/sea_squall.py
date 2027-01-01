"""A single exterior cut before Yosuke's storm, on either chart."""
from copy import deepcopy
from kudo_staging import code

CHARTS=("M490","M491")
LINE="By dusk the sky is black, and the sea stands up."


def cue(name):
    return code(f'::Rokugan.seaSquall("{name}");')


def approach(room):
    page=room["event"]["#4#"]["page"][1]
    assert page["trigger"]==5 and page["reqs"]==[dict(lvar="G394",op="==",rvar=True)]
    landfall,choice=page["cmdblock"]
    assert landfall["text"].startswith("Landfall: the Isle of the Heavenly Sheen")
    assert (choice["text0"],choice["text1"])==("Go ashore.","Keep sailing.")
    yes,no=choice["cmdblocks"]
    assert no==[] and len(yes)==1
    assert yes[0]["reqs"]==[dict(lvar="G395",op="==",rvar=True)]
    repeat,first=yes[0]["cmdblocks"]
    assert repeat[-1]["dest"]["mapid"]=="M225" and first[-1]["dest"]["mapid"]=="M224"
    return first


def _apply(room,enabled):
    first=approach(room)
    if len(first)==4:
        assert first[0]==cue("rise") and first[2]==cue("end")
        first[:]=first[1::2]
    line,move=first
    assert line["cmd"]=="cmd_showmsg" and line["name"]=="" and line["text"]==LINE
    assert move["cmd"]=="cmd_mapmove"
    if enabled:first[:]=[cue("rise"),line,cue("end"),move]


def stage(maps):
    for mid in CHARTS:
        if mid in maps:_apply(maps[mid], True)


def original(room,mid):
    raw=deepcopy(room)
    if mid in CHARTS:_apply(raw,False)
    return raw
