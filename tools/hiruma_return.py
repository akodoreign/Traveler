"""At the door to the lord's hall, Okura waits until the player defeats her."""
from copy import deepcopy

from kudo_staging import flag


def _door(room):
    commands = room["event"]["#3#"]["page"][0]["cmdblock"]
    warning, choice = commands
    assert choice["cmd"] == "cmd_choices" and choice["cmdblocks"][0][0]["dest"]["mapid"] == "M463"
    if warning["cmd"] == "cmd_if":
        assert warning["reqs"] == [flag("G1218", False)]
        (line,), otherwise = warning["cmdblocks"]
        assert not otherwise
    else:
        line = warning
    assert line["cmd"] == "cmd_showmsg" and line["text"] == "The lord's hall. Something on the throne is waiting."
    return commands, line


def stage(maps):
    if "M185" in maps:
        commands, line = _door(maps["M185"])
        if commands[0] is line:
            commands[0] = dict(cmd="cmd_if", reqs=[flag("G1218", False)], cmdblocks=[[line], []])


def original(room, mid):
    clean = deepcopy(room)
    if mid == "M185":
        commands, line = _door(clean)
        commands[0] = line
    return clean
