"""A clear-save notice that also fits travelers who already beat the Orochi."""
from copy import deepcopy


OLD = ("(The finale is cleared. It can be played again from the Shinomen, for the other ally shots and "
       "codas. Two more roads open from the shrine gate: the deep Shadowlands, and a storm off the Crane coast.)")
NOTICE = ("(The finale is cleared. Replay it from the Shinomen to see other allies and endings. "
          "At the shrine gate, the Crab rider can take you to the Kaiu Wall and the ship's master to the Crane coast.)")


def _notice(room):
    commands = room["event"]["#19#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
    line, menu = commands[-2:]
    assert line["cmd"] == "cmd_showmsg" and line["name"] == "" and line["text"] in (OLD, NOTICE)
    assert menu["cmd"] == "cmd_choices" and menu["cmdblocks"][0][0]["key"] == "menu_save"
    return line


def stage(maps):
    if "M445" in maps:
        _notice(maps["M445"])["text"] = NOTICE


def original(room, mid):
    clean = deepcopy(room)
    if mid == "M445":
        _notice(clean)["text"] = OLD
    return clean
