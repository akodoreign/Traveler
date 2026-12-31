"""Record Tamotsu's promise on the branch where Shahai stays with him."""
from copy import deepcopy

OLD = "Keep her close."
KEEP = "Keep her close. Promise a rice cake."


def _choice(room):
    encounter = room["event"]["#9#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
    branch = encounter[6]
    assert branch["reqs"] == [{"lvar": "G1000", "op": "==", "rvar": True}]
    menu = branch["cmdblocks"][0][0]
    assert menu["cmd"] == "cmd_choices" and menu["text0"] == "Send her back with Daiyu."
    assert menu["text1"] in (OLD, KEEP)
    assert menu["cmdblocks"][1][0]["lvar"] == "G1028"
    return menu


def stage(maps):
    if "M411" in maps:
        _choice(maps["M411"])["text1"] = KEEP


def original(room):
    result = deepcopy(room)
    _choice(result)["text1"] = OLD
    return result
