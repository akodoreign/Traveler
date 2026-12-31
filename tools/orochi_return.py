"""Offer the return voyage without replaying the sighting after X173."""
from copy import deepcopy

from kudo_staging import flag


# Each pair of pages serves the same destination on different save histories.
STOPS = {
    "M445": (((21, 0), (501, 0)), "Sail out to the storm. (Two days)",
             "Sail out on calm seas. (Two days)", "M491"),
    "M491": (((6, 1), (6, 2)), "Sail into it.", "Cross the calm water.", "M464"),
}


def _trip(mid, commands):
    _, outward, returning, target = STOPS[mid]
    choice = commands[-1]
    assert choice["cmd"] == "cmd_choices" and choice["text0"] == outward
    sail, decline = choice["cmdblocks"]
    assert sail[-1]["dest"]["mapid"] == target
    assert choice["text1"] == "Not now." and not decline
    # A menu only. Both arms retain the original crossing, fade and destination.
    calm = deepcopy(choice)
    calm["text0"] = returning
    return [dict(cmd="cmd_if", reqs=[flag("G1221")], cmdblocks=[[calm], commands])]


def _pages(mid, room):
    for number, page in STOPS[mid][0]:
        yield room["event"][f"#{number}#"]["page"][page]


def original(room, mid):
    """Recover the pre-return pages for the dialogue and travel checks."""
    clean = deepcopy(room)
    for page in _pages(mid, clean):
        commands = page["cmdblock"]
        if commands[0]["cmd"] == "cmd_if":
            first = commands[0]["cmdblocks"][1]
            assert _trip(mid, first) == commands
            page["cmdblock"] = first
    return clean


def stage(maps):
    for mid in STOPS:
        if mid not in maps:
            continue
        for page in _pages(mid, maps[mid]):
            commands = page["cmdblock"]
            if commands[0]["cmd"] == "cmd_if":
                assert commands == _trip(mid, commands[0]["cmdblocks"][1])
                continue
            # gen_maps may give both events the same list. Replace the page
            # reference so the first meeting remains untouched on both copies.
            page["cmdblock"] = _trip(mid, commands)
