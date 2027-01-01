"""Third Akodo clue. All seven routes share Togawa's discovery; only #7 revisits it."""
from copy import deepcopy

from kudo_staging import code
from second_report import SITES

VISIT="::Rokugan.chapelCry("


def conditions(room,mid):
    def walk(seq):
        for c in seq:
            arms=c.get("cmdblocks",[])
            if arms and arms[0] and arms[0][0].get("lvar")=="G455":
                assert c["cmd"]=="cmd_if" and c["reqs"]==[
                    {"lvar":"G453","op":"==","rvar":3},{"lvar":"G455","op":"==","rvar":False}]
                assert arms[0][0]["rvar"] is True
                yield c
            else:
                for arm in arms:
                    yield from walk(arm)
    for k in SITES[mid]:
        event=room["event"][f"#{k}#"]["page"][int(mid!="M245")]
        nested=list(walk(event["cmdblock"]))
        assert len(nested)==(2 if (mid,k)==("M245",7) else 1)
        yield from nested


def plain(row):
    return [c for c in row if not c.get("code","").startswith(VISIT)]


def original(room,mid):
    raw=deepcopy(room)
    if mid in SITES:
        for c in conditions(raw,mid):
            c["cmdblocks"]=[plain(c["cmdblocks"][0])]
    if mid=="M243":
        row=raw["event"]["#7#"]["page"][1]["cmdblock"]
        row[:]=plain(row)
    return raw


def stage(maps):
    def cue(key):
        return code(f'{VISIT}"{key}");')
    for mid in SITES:
        if mid not in maps:continue
        for c in conditions(maps[mid],mid):
            old=c["cmdblocks"][0]
            clean=plain(old)
            flag,cry,line=clean
            assert cry["text"].startswith("A cry from the chapel.")
            assert line["name"]=="Akodo Ijako" and line["text"].startswith("Not a hand.")
            new=[flag,cue("found"),cry,cue("examine"),line,cue("end")]
            assert old in (clean,new)
            c["cmdblocks"]=[deepcopy(new)]
        if mid=="M243":
            row=maps[mid]["event"]["#7#"]["page"][1]["cmdblock"]
            clean=plain(row)
            assert len(clean)==1 and clean[0]["text"]=="Where Kitsu Togawa knelt, only his prayer beads."
            new=[cue("beads"),*clean,cue("end")]
            assert row in (clean,new)
            row[:]=new
