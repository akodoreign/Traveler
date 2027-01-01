"""The rice cake on the valley road, separate from the later banquet."""
from copy import deepcopy
from kudo_staging import code

PREFIX = "::Rokugan.shahaiSleeve("


def cue(name):
    return code(f'{PREFIX}"{name}");')


def block(room):
    return room["event"]["#2#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]


def original(room, mid):
    room = deepcopy(room)
    if mid == "M413":
        b = block(room)
        for commands in [b] + [arm for c in b for arm in c.get("cmdblocks", ())]:
            commands[:] = [c for c in commands if not c.get("code", "").startswith(
                (PREFIX, "::Rokugan.ironFork("))]
    return room


def stage(maps):
    if "M413" not in maps:
        return
    old = maps["M413"]
    base = original(old, "M413")
    after = deepcopy(base)
    b = block(after)
    assert b[0]["lvar"] == "G1031" and b[12]["lvar"] == "G1227"
    for i, flag in ((7, "G1000"), (8, "G1028")):
        assert b[i]["reqs"] == [{"lvar": flag, "op": "==", "rvar": True}]
    meeting, song = [b[i]["cmdblocks"][0] for i in (7, 8)]
    assert len(meeting) == 3 and "tugs" in meeting[0]["text"]
    assert [c["name"] for c in meeting[1:]] == ["Iuchi Shahai", "Ide Tamotsu"]
    assert len(song) == 1 and "her own" in song[0]["text"]
    meeting[:] = [cue("tug"), cue("palm"), meeting[0], cue("promise"), meeting[1],
                  cue("flourish"), cue("share"), meeting[2]]
    # A legacy G1028-only state keeps its original line and never starts a cast.
    song.insert(0, cue("bite"))
    assert b[13]["reqs"] == [{"lvar":"G1028","op":"==","rvar":False}]
    fork = b[13]["cmdblocks"][0]
    assert len(fork) == 3 and fork[1]["itemid"] == "I416" and fork[1]["num"] == 1
    fork[0:1] = [code('::Rokugan.ironFork("show");'), code('::Rokugan.ironFork("take");'),
                 fork[0], code('::Rokugan.ironFork("end");')]
    b.insert(9, cue("end"))
    assert old in (base, after)
    old["event"]["#2#"] = after["event"]["#2#"]
