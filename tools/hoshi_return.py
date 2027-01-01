"""The eight chapter ends after the travelers have already gathered at Hoshi.

Keep the first reading, the chapter flags and the authored traveler selector.
The latter also supplies the continuation for saves made on the old selector.
"""
from copy import deepcopy

from kudo_staging import choice, code, either, flag, msg


# Event, journey and save continuation. The Crane and Dragon read a letter.
SITES = {
    "M151": (89, 100, 4), "M509": (106, 101, 14), "M529": (103, 102, 11),
    "M273": (94, 103, 16), "M297": (95, 104, 9), "M379": (97, 105, 18),
    "M413": (83, 106, 8), "M438": (102, 107, 6),
}
HOME = "The eight of you can return to the inn in Hoshi-no-Ichi."
TRAVEL = "Return to the inn."
STAY = "Stay here."


def _joined():
    return [flag("G1801"), flag("G1160", 0), *(flag(f"G{i}") for i in range(1234, 1242))]


def _commands(room, event):
    return room["event"][f"#{event}#"]["page"][0]["cmdblock"]


def _loop(commands):
    return commands[-1]["cmdblocks"][0]


def _apply(room, mid):
    event, pid, checkpoint = SITES[mid]
    body = _commands(room, event)
    save, direct, decline = body[4]["cmdblocks"]
    if (len(body) != 5 or body[3] != msg('${::Rokugan.pathEndText("P%d")}' % pid)
            or body[2].get("lvar") != f"G{1234+pid-100}"
            or decline not in ([], [code("::rpgstage.searchpush = 0;")]) or save[3:] != direct
            or save[0].get("code") != f'::rpgvar["G1398"] = {checkpoint};'
            or save[1].get("key") != "menu_save"):
        raise ValueError("Check road ending at " + mid)
    prompt, paths = _loop(direct)
    finale = paths["cmdblocks"][8][1]["cmdblocks"][0]
    transfer = finale[-1]
    if (prompt != msg("Whose road next?") or transfer.get("cmd") != "cmd_mapmove"
            or transfer["dest"] != {"mapid": "M120", "pos": [10.5, None, 6.0, 0.0]}):
        raise ValueError("Check Hoshi transfer at " + mid)

    # Saving here is a stationary save. Do not schedule a second scene on load.
    menu = choice("Save here.", [deepcopy(save[1])], TRAVEL, [deepcopy(transfer)])
    menu["text2"] = STAY
    # M273 clears a lingering Check on declining at this stone.
    menu["cmdblocks"].append(deepcopy(decline))
    body[3] = either(_joined(), [msg(HOME), menu, {"cmd": "cmd_ret"}], [body[3]])

    # A previous build may already have saved G1398. The resume macro starts
    # *after* the old save UI, so let the player decline the trip there too.
    resume = choice(TRAVEL, [deepcopy(transfer)], STAY, deepcopy(decline))
    branched = either(_joined(), [msg(HOME), resume, {"cmd": "cmd_ret"}], [prompt])
    for route in (save, direct):
        _loop(route)[0] = deepcopy(branched)


def original(room, mid):
    result = deepcopy(room)
    body = _commands(result, SITES[mid][0])
    if body[3].get("cmd") == "cmd_if":
        body[3], = body[3]["cmdblocks"][1]
        for route in body[4]["cmdblocks"][:2]:
            loop = _loop(route)
            loop[0], = loop[0]["cmdblocks"][1]
        check = deepcopy(result)
        _apply(check, mid)
        if check != room:
            raise ValueError("Edited return menu at " + mid)
    return result


def unstage(maps):
    """Remove only these menus before resume_pass numbers the original saves.

    The new Save here does not owe a transfer. A recursive search for the
    next transfer would incorrectly link it to the *other* traveler's menu.
    """
    for mid, (event, _, _) in SITES.items():
        if mid not in maps or f"#{event}#" not in maps[mid]["event"]:
            continue
        body = _commands(maps[mid], event)
        if body[3].get("cmd") == "cmd_if":
            body[:] = _commands(original(maps[mid], mid), event)


def stage(maps):
    """Run after resume_pass, when every save has its correct continuation."""
    for mid, (event, _, _) in SITES.items():
        if mid not in maps or f"#{event}#" not in maps[mid]["event"]:
            continue
        room = maps[mid]
        if _commands(room, event)[3].get("cmd") == "cmd_if":
            original(room, mid)
        else:
            _apply(room, mid)
