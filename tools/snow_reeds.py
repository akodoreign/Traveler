"""The road through Cakon is public. Sadanobu's chase follows Chapter One."""

from copy import deepcopy

from kudo_staging import flag


DONE = flag("G1055")
UNFOUGHT = flag("G1064", False)
CLEAR = dict(cmd="cmd_script", code="::rpgstage.searchpush = 0;", desc="SCRIPT")


def alter(room, undo):
    events = room["event"]
    if (events["#114#"].get("dest") != {"mapid": "M424", "evid": 1}
            or events["#114#"].get("reqs0") != [flag("G1066")]
            or events["#2#"].get("reqs0")):
        raise ValueError("Check the river road exits")
    # Only the silent set of actors used by this encounter. All edge
    # portals and the separate Check that goes back to Cakon stay open
    # under their original conditions, including on an old reverse visit.
    roles = ("EP1129", "EP1300", "EP1300", "EP1300", "EP326")
    for number, model in enumerate(roles, 3):
        actor = events[f"#{number}#"]
        p, = actor["page"]
        if (actor.get("mdlid") != model or p["trigger"] or p["cmdblock"]
                or actor.get("reqs0") not in ([UNFOUGHT], [UNFOUGHT, DONE])):
            raise ValueError(f"Unexpected ambush role #{number}")
        actor["reqs0"] = [UNFOUGHT] if undo else [UNFOUGHT, DONE]
    for key, index, pos, trigger, old in (
        ("#8#", 0, [50, 4, 19, 2], 5, [UNFOUGHT, flag("G1063")]),
        ("#9#", 1, [32, 4, 19, 2], 6, [flag("G1063", False)]),
    ):
        event = events[key]
        page = event["page"][index]
        body, = page["cmdblock"]
        prev = old if index else None
        reqs = (prev or []) + [DONE]
        if (event["pos"] != pos or page["trigger"] != trigger or body["cmd"] != "cmd_if"
                or body.get("reqs") not in (old, old + [DONE]) or page.get("reqs") not in (prev, reqs)):
            raise ValueError("Check M422 " + key)
        # Guard the selected page and the command the story compass reads.
        page["reqs"] = prev if undo else reqs
        body["reqs"] = old if undo else old + [DONE]


def first_night(room, undo):
    # One Check at the inn must not also recruit Yosai or start cooking.
    # The two neighboring offers remain available on their own Checks.
    keeper = room["event"]["#7#"]
    page = keeper["page"][0]
    body = page["cmdblock"]
    if (keeper["pos"] != [83, 4, 25, 2] or keeper.get("reqs0") != [flag("G1067")]
            or page["trigger"] != 2 or page.get("reqs") or len(body) < 2
            or body[1]["cmd"] != "cmd_choices" or body[1]["text0"] != "Rest for the night. (Night one)"
            or body[2:] not in ([], [CLEAR])):
        raise ValueError("Check the first night at Floating Flowers")
    body[2:] = [] if undo else [CLEAR.copy()]


def stage(maps):
    if "M422" in maps:
        alter(maps["M422"], False)
    if "M424" in maps:
        first_night(maps["M424"], False)


def original(room, mid):
    out = deepcopy(room)
    if mid == "M422":
        alter(out, True)
    if mid == "M424":
        first_night(out, True)
    return out
