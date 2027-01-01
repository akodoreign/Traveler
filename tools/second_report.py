"""The second Akodo clue, at each of the seven places it can be earned."""
from copy import deepcopy

from kudo_staging import code

SITES={"M242":(13,16),"M243":(6,),"M245":(5,7),"M246":(3,)}
OUTSIDE="::Rokugan.ridingIn("
INSIDE="::Rokugan.hearScouts("


def conditions(room,mid):
    def find(commands):
        for c in commands:
            arms=c.get("cmdblocks",())
            if arms and arms[0] and arms[0][0].get("lvar")=="G454":
                assert c["cmd"]=="cmd_if" and c["reqs"]==[
                    {"lvar":"G453","op":"==","rvar":2},{"lvar":"G454","op":"==","rvar":False}]
                assert arms[0][0]["rvar"] is True
                yield c
            else:
                for child in arms:
                    yield from find(child)
    for i in SITES.get(mid,()):
        page=0 if mid=="M245" else 1
        calls=list(find(room["event"][f"#{i}#"]["page"][page]["cmdblock"]))
        assert len(calls)==(2 if (mid,i)==("M245",7) else 1)
        yield from calls


def reports(room,mid):
    return (c["cmdblocks"][0] for c in conditions(room,mid))


def voice_only(seq):
    after=[c for c in seq if not c.get("code","").startswith((INSIDE,OUTSIDE))]
    assert len(after)==3 and after[1]["text"]=="Scouts ride in through the gate."
    assert after[2]["name"]=="Akodo Ukita" and after[2]["text"].startswith("Crane banners. Three ri.")
    return after


def original(room,mid):
    raw=deepcopy(room)
    for seq in reports(raw,mid):
        seq[:]=voice_only(seq)
    return raw


def stage(maps):
    for mid in SITES:
        if mid not in maps:continue
        for index,condition in enumerate(conditions(maps[mid],mid)):
            seq=condition["cmdblocks"][0]
            clean=voice_only(seq)
            flag,arrival,warning=clean
            inside=[] if mid=="M242" else [code(f'{INSIDE}"{key}");') for key in ("wake","steps","end")]
            if mid=="M245" and index==2:
                # The second #7 branch waits for dinner under a black color0 layer.
                ozaki=maps[mid]["event"]["#7#"]["page"][0]["cmdblock"]
                menu=next(c for c in ozaki if c["cmd"]=="cmd_choices")
                assert menu["text1"]=="Come back at dinner."
                dinner=menu["cmdblocks"][1]
                assert any(c.get("sfxid")=="color0" and c.get("color")==255 for c in dinner)
                assert dinner[-1]["cmd"]=="cmd_screenfxoff"
                assert any(condition is branch for c in dinner for arm in c.get("cmdblocks",())
                           for branch in arm)
                inside.insert(0,code(f'{OUTSIDE}"dinner");'))
            ride,report,end=[code(f'{OUTSIDE}"{key}");') for key in ("ride","report","end")]
            built=[flag,*inside,ride,arrival,report,warning,end]
            assert seq in (clean,built)
            # gen_maps.clue shares ESC2 among every source arm. Detach at
            # the containing condition so a dinner never darkens the others.
            condition["cmdblocks"]=[deepcopy(built)]
