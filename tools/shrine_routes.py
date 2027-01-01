"""Directions from Osano-Wo and the two mutually exclusive pairs at its gate."""

from copy import deepcopy


RIDE = "(Take the Fallen road beyond the Shinomen gate to reach Shiro Hiruma. Recommended level 61.)"
AFTER = "(The Fallen road into the deep Shadowlands begins just beyond the Shinomen gate. Recommended level 61.)"
SAIL = "(Once at sea, sail south to the black water to face the Orochi. Recommended level 95+.)"

# The regional journey and the clear save have different riders at the gate.
RIDERS = {
    500: ("(The deep Shadowlands. Recommended level 61.)", RIDE),
    20: ("(The post-game: the deep Shadowlands, Lv 61+. Recommended level 61.)", AFTER),
}
STORM = ("(A superboss: the Orochi. Recommended level 95+.)", SAIL)


def place_departures(maps):
    """Use the same positions as a fresh M445 build, clear of the gate Check."""
    if "M445" not in maps:
        return
    events = maps["M445"]["event"]
    for late, early, model, prior, x in ((20, 500, "EP347", [118, 4, 19, 2], 101),
                                         (21, 501, "EP485", [114, 4, 17, 2], 107)):
        after, before = events[f"#{late}#"], events[f"#{early}#"]
        gate = [{"lvar": "G1207", "op": "==", "rvar": True}]
        journey = [{"lvar": "G1801", "op": "==", "rvar": True},
                   {"lvar": "G1207", "op": "==", "rvar": False}]
        if (after["reqs0"] != gate or before["reqs0"] != journey
                or any(e["mdlid"] != model or len(e["page"]) != 1 or e["page"][0].get("reqs")
                       or e["page"][0]["trigger"] != 2 for e in (before, after))
                or before["pos"] != [x, 4, 17, 2] or after["pos"] not in (prior, before["pos"])):
            raise ValueError(f"Check the two departure pages #{late} and #{early}")
        after["pos"] = before["pos"].copy()


def _replace(room, restore=False):
    for eid in (500, 20, 501, 21):
        commands = room["event"][f"#{eid}#"]["page"][0]["cmdblock"]
        if eid in RIDERS:
            label, target = RIDERS[eid], "M457"
        else:
            label, target = STORM, "M491"
            # orochi_return leaves the defeated sea's calm crossing alone.
            if commands[0]["cmd"] == "cmd_if":
                guard, = commands
                if guard["reqs"] != [{"lvar": "G1221", "op": "==", "rvar": True}]:
                    raise ValueError("Check the Orochi's return condition")
                commands = guard["cmdblocks"][1]
        line, menu = commands[-2:]
        if (line["cmd"] != "cmd_showmsg" or line["name"] or line["text"] not in label
                or menu["cmd"] != "cmd_choices"
                or menu["cmdblocks"][0][-1]["dest"]["mapid"] != target):
            raise ValueError(f"Check departure from Osano-Wo at #{eid}")
        line["text"] = label[0 if restore else 1]


def stage(maps):
    if "M445" in maps:
        place_departures(maps)
        _replace(maps["M445"])


def original(room):
    result = deepcopy(room)
    _replace(result, restore=True)
    return result
