"""Mamoru's tea, the eight-legged shadow, and the embers left after the fight."""
from copy import deepcopy

from kudo_staging import code, flag, wait

CALL = "::Rokugan.hermitFire("
FIRE = [flag("G1186", False)]
IDLE = FIRE + [flag("G1185", False)]


def beat(what, ms):
    result = [code(f'{CALL}"{what}");')]
    if ms:
        result.append(wait(ms))
    return result


def outer(room):
    return room["event"]["#9#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]


def unstage(block):
    src = []
    i = 0
    while i < len(block):
        c = block[i]
        i += 1
        if c.get("code", "").startswith(CALL):
            if i < len(block) and block[i]["cmd"] == "cmd_wait":
                i += 1
        else:
            for arm in c.get("cmdblocks", []):
                arm[:] = unstage(arm)
            src.append(c)
    return src


def original(room):
    before = deepcopy(room)
    events = before["event"]
    if events["#5#"]["reqs0"] == IDLE:
        for n in ("#3#", "#4#"):
            assert events[n]["reqs0"] == FIRE
            events[n]["reqs0"] = None
        events["#5#"]["reqs0"] = deepcopy(FIRE)
        src = outer(before)
        src[:] = unstage(src)
    return before


def stage(maps):
    room = maps.get("M451")
    if not room:
        return
    events = room["event"]
    if events["#5#"]["reqs0"] == IDLE:
        return
    before = deepcopy(room)
    for name, model in [("#3#", "EP355"), ("#4#", "CE000")]:
        e = events[name]
        assert e["mdlid"] == model and e["reqs0"] is None
        e["reqs0"] = deepcopy(FIRE)
    assert events["#5#"]["mdlid"] == events["#10#"]["mdlid"] == "EP1163"
    assert events["#5#"]["reqs0"] == FIRE
    events["#5#"]["reqs0"] = deepcopy(IDLE)

    story = outer(room)
    assert story[0]["lvar"] == "G1184"
    i, = [n for n, c in enumerate(story) if c["cmd"] == "cmd_choices"]
    tea, fight = story[i]["cmdblocks"]
    assert tea[-1]["lvar"] == "G1185"
    assert fight[3]["cmd"] == "cmd_battle1" and fight[3]["gid"] == 166
    assert fight[4]["lvar"] == "G1186"
    # The guide's optional comment and the journal command stay together with their own guards.
    tea[:] = [
        *beat("bow", 1312), tea[0], *beat("pour", 1895), tea[1],
        *beat("smell", 1028), *tea[2:5], *beat("lean", 1097), tea[5],
        *beat("two", 952), *tea[6:8], *beat("margin", 663), tea[8],
        *beat("roots", 1062), *tea[9:], *beat("end", 0),
    ]
    fight[:] = [
        *beat("still", 995), fight[0], *beat("stand", 1720), fight[1],
        *beat("brood", 1090), fight[2], *beat("end", 0), fight[3],
        fight[4], *beat("ash", 1740), fight[5], *beat("end", 0),
    ]
    assert story[i - 1]["text"] == "Sit, or don't."
    guide = beat("witness", 820)
    if story[4]["cmd"] == "cmd_if":
        assert flag("G1178") in story[4]["reqs"]
        story[4]["cmdblocks"][0][:0] = guide
        guide = []
    story[:] = [
        story[0], *beat("roast", 1745), story[1], *beat("branches", 1646),
        story[2], story[3], *guide, *story[4:i - 4],
        *beat("visitor", 1026), *story[i - 4:i - 2], *beat("rise", 1180), *story[i - 2:],
    ]
    assert original(room) == before
