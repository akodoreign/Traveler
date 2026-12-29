"""A glimpse of the coil and Yosuke the Bold across the gunwale."""
from copy import deepcopy
from kudo_staging import code, wait, setv


def script(name,ms=0):
    cue=code('::Rokugan.squallBeat("'+name+'");')
    return [cue,wait(ms)] if ms else [cue]


def speech(maps):
    return maps["M224"]["event"]["#1#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def stage(maps):
    if "M224" not in maps:return
    body=speech(maps)
    if body[1]==script("watch")[0]:return
    # The lore pass may already have supplied the Orochi gloss.
    # Both forms carry the same original commands and transfer.
    has_note=body[5].get("text","").startswith("The Orochi:")
    target=body
    if not has_note:body=body[:5]+[None]+body[5:]
    if (body[0]!=setv("G413") or body[9]["cmd"]!="cmd_battle1" or body[9]["gid"]!=37 or
            body[9]["losefunc"]!=0 or body[13]!=setv("G395") or body[-1]["dest"]["mapid"]!="M225"):
        raise ValueError("Check the Squid's second ship and shore")
    if not all(body[i]["text"].startswith(begin)for i,begin in (
            (1,"Night. A storm."),(4,"Waves don't have eyes!"),(6,"Through the rain"),
            (8,"Yosuke's crew"),(10,"Yosuke's ship"),(14,"By dawn the storm"))):
        raise ValueError("Review the storm witnesses")
    # The opening and dawn narrations control the field's light. Leave
    # them in place, including the exact landing and the signed replies.
    target[:]=[
        body[0], *script("watch"),body[1],*script("coil",2240),*script("point",817),
        body[2],*script("wave",538),body[3],*script("eyes",600),body[4],*([body[5]] if has_note else []),
        *script("sail",1740),body[6],*script("bold",849),body[7],body[8],
        *script("release"),body[9],*script("scatter",1740),body[10],
        *script("spent",651),body[11],*script("answer",688),*body[12:15],
        *script("sand",1360),*body[15:-1],*script("release"),body[-1],
    ]


def unstaged(event):
    event=deepcopy(event)
    seq=event["page"][1]["cmdblock"][0]["cmdblocks"][0]
    skip=False
    original=[]
    for c in seq:
        if c.get("code","").startswith("::Rokugan.squallBeat("):
            skip=True
            continue
        if not skip or c["cmd"]!="cmd_wait":
            original.append(c)
        skip=False
    seq[:]=original
    return event
