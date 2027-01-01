"""Give Yosai his line and departure while he still owns his party slot."""
from copy import deepcopy

import crane_camp as camp


def cue(key):
    return camp.code(f'::Rokugan.ridgeFarewell("{key}");')


COMPANY, ROAD, END = (cue(k) for k in ("company", "road", "end"))


def change(room, on):
    start = camp.touch(room["event"], 7)
    welcome = start[2]
    assert welcome["reqs"] == camp.SPLIT + [camp.flag("G380")]
    check, crowded, restore = welcome["cmdblocks"][0][-3:]
    assert check == camp.code("W = ::Rokugan.craneOverflow();") and restore == camp.REJOIN
    assert crowded["reqs"] == [camp.flag("W")]
    arm, = crowded["cmdblocks"]
    if len(arm) == 7:
        first, line, road, close, remove, clear, notice = arm
        assert (first, road, close) == (COMPANY, ROAD, END)
    else:
        remove, clear, line, notice = arm
    assert remove == dict(cmd="cmd_memberop", op=0, playerid="P132", slot=None)
    assert clear == camp.setv("G608", False)
    assert line["cmd"] == "cmd_showmsg" and line["name"] == "Togashi Yosai"
    assert notice["cmd"] == "cmd_showmsg" and not notice["name"]
    # No waits or input between the old member operation and G608.
    if on:
        arm[:] = [COMPANY, line, ROAD, END, remove, clear, notice]
    else:
        arm[:] = [remove, clear, line, notice]


def stage(maps):
    if "M215" in maps:
        change(maps["M215"], True)


def original(room, mid):
    old = deepcopy(room)
    if mid == "M215":
        change(old, False)
    return old
