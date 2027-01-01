"""Hiruma Goro's lesson at Kyuden Hida. G1224 remains the sole skill award."""
from copy import deepcopy

from kudo_staging import code,flag


def cue(key):
    return code(f'::Rokugan.dojoLesson("{key}");')


KEYS=("lesson","mountain","gate","end")


def project(room,active):
    e=room["event"]["#2#"]
    if e.get("mdlid")!="EP381" or len(e["page"])!=3:
        raise ValueError("Review the teacher or lesson pages in the Hida dojo")
    p=e["page"][1]
    if p.get("trigger")!=2 or flag("G216") not in p["reqs"]:
        raise ValueError("Review the court requirement before teaching the kata")
    rows=p["cmdblock"]
    lesson,ready,gate,end=map(cue,KEYS)
    plain=[c for c in rows if c not in (lesson,ready,gate,end)]
    if (len(plain)!=4 or [c["cmd"] for c in plain]!=
            ["cmd_showmsg","cmd_compute","cmd_showmsg","cmd_showmsg"] or
            not plain[0]["text"].startswith("The court let you go?") or
            plain[0]["name"]!=plain[3]["name"] or plain[0]["name"]!="Hiruma Goro" or
            plain[1]!={"cmd":"cmd_compute","lvar":"G1224","op":"=","rvar":True} or
            "Striking as Earth" not in plain[2]["text"] or "Kage" not in plain[3]["text"]):
        raise ValueError("Review the original instruction, award and farewell")
    # Wait on the opening demonstration before the original flag is set,
    # even if the player dismissed Goro's line immediately.
    staged=[lesson,plain[0],ready,*plain[1:3],gate,plain[3],end]
    if rows not in (plain,staged):
        raise ValueError("Incomplete Hida lesson")
    rows[:]=staged if active else plain


def stage(maps):
    if "M164" in maps:project(maps["M164"],True)


def original(room,mid):
    raw=deepcopy(room)
    if mid=="M164":project(raw,False)
    return raw
