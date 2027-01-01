"""A drawn sword, two battles and an answer on any fourth Akodo clue."""
from copy import deepcopy

from kudo_staging import code
from second_report import SITES

VISIT="::Rokugan.guestWing("
SOLO_BEGIN='::Rokugan.soloBegin( "P103");'
SOLO_END='::Rokugan.soloEnd();'


def conditions(room,mid):
    def walk(seq):
        for c in seq:
            arms=c.get("cmdblocks",[])
            if arms and arms[0] and arms[0][0].get("lvar")=="G457":
                assert c["cmd"]=="cmd_if" and c["reqs"]==[
                    {"lvar":"G453","op":"==","rvar":4},{"lvar":"G457","op":"==","rvar":False}]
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
    return [c for c in row if not c.get("code","").startswith(VISIT)
            and c.get("code") not in (SOLO_BEGIN,SOLO_END)]


def original(room,mid):
    raw=deepcopy(room)
    if mid in SITES:
        for c in conditions(raw,mid):
            c["cmdblocks"]=[plain(c["cmdblocks"][0])]
    return raw


PRE=("steel","red","jade","end")
FALL=("collapse","chains","day","honor","truth","test","stand","end")
RETURN=("verdict","listen","other","grandfather","ask","dead","used","end")


def cues(row):
    """Use the original battles as anchors. Never duplicate a time-of-exit op."""
    x49,x52=[n for n,c in enumerate(row) if c["cmd"]=="cmd_battle1"]
    assert [(row[i]["gid"],row[i]["losefunc"]) for i in (x49,x52)]==[(49,0),(52,1)]
    assert row[x49-3]["text"].startswith("A scream from the guest wing.")
    assert row[x49+1]["text"].startswith("Matsu Nagai collapses")
    assert row[x49+8]["text"].startswith("A duel: first blood,")
    assert row[x52-1]["cmd"]=="cmd_if" and row[x52+1]["cmd"]=="cmd_if"
    assert row[x52+2]["text"]=="Win or lose, Shiba Ashimita grants the day."
    assert row[x52+6]["text"]=="Your grandfather?"
    assert row[x52+7]["text"].startswith("Dead before I was born.")
    assert row[x52+9]["lvar"]=="G462"
    return dict([*enumerate(PRE,x49-3),*enumerate(FALL,x49+1),*enumerate(RETURN,x52+2)])


def stage(maps):
    for mid in SITES:
        if mid not in maps:continue
        for c in conditions(maps[mid],mid):
            old=c["cmdblocks"][0]
            row=plain(old)
            hooks=cues(row)
            new=[]
            for i,cmd in enumerate(row):
                if i in hooks:new.append(code(f'{VISIT}"{hooks[i]}");'))
                # Yosai steps aside first. Only Shizue may answer the challenge.
                # Restore the other Travelers before Yosai returns, even on a loss.
                duel=cmd["cmd"]=="cmd_battle1" and cmd["gid"]==52
                if duel:new.append(code(SOLO_BEGIN))
                new.append(cmd)
                if duel:new.append(code(SOLO_END))
            assert old in (new,row)
            c["cmdblocks"]=[deepcopy(new)]
