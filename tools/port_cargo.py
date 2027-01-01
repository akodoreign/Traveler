"""Only the pre-departure observation at the White Wing's stern."""
from copy import deepcopy
from kudo_staging import code

START = code('::Rokugan.portCargo("loading");')
END = code('::Rokugan.portCargo("end");')


def page(room):
    event = room["event"]["#14#"]
    assert event["reqs0"] == [dict(lvar="G385",op="==",rvar=True)]
    closed, open_ = event["page"]
    assert not closed["reqs"] and closed["trigger"] == open_["trigger"] == 5
    assert open_["reqs"] == [dict(lvar="G388",op="==",rvar=True)]
    deck, menu = open_["cmdblock"]
    assert deck["cmd"] == "cmd_showmsg"
    board, leave = menu["cmdblocks"]
    assert not leave and board[-1]["dest"]["mapid"] == "M221"
    return closed["cmdblock"]


def update(room, enable):
    rows = page(room)
    if len(rows) == 3:
        assert rows[0] == START and rows[2] == END
        rows[:] = rows[1:2]
    line, = rows
    assert line["cmd"] == "cmd_showmsg" and "crew are still loading" in line["text"]
    if enable:
        rows[:] = [START,line,END]


def stage(maps):
    if "M220" in maps:
        update(maps["M220"],True)


def original(room,mid):
    old=deepcopy(room)
    if mid=="M220":
        update(old,False)
    return old
