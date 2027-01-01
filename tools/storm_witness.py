"""The Crane sailor's account at Osano-Wo and the water off the coast.

Apply after orochi_return and shrine_routes. Keep their entire calm branch
and preserve each event's wrappers, notice, decline and original voyage.
"""
from copy import deepcopy

from kudo_staging import code, flag
from orochi_return import STOPS
from shrine_routes import SAIL


CALL = "::Rokugan.stormWitness("
CUES = {"M445": ("jade", "eyes", "master", "end"), "M491": ("turn", "end")}


def cue(k):
    return code(f'{CALL}"{k}");')


def project(room, mid, undo):
    sites, outward, returning, target = STOPS[mid]
    replacements = []
    for eid, ix in sites:
        event = room["event"][f"#{eid}#"]
        page = event["page"][ix]
        if mid == "M445":
            assert event["mdlid"] == "EP485" and event["pos"] == [107, 4, 17, 2]
            assert event["reqs0"] == ([flag("G1207")] if eid == 21 else
                                      [flag("G1801"), flag("G1207", False)])
            assert page["trigger"] == 2 and not page["reqs"]
        else:
            assert page["trigger"] == 5 and page["reqs"] == [flag("G1801" if ix == 1 else "G1207")]
        guard, = page["cmdblock"]
        assert guard["cmd"] == "cmd_if" and guard["reqs"] == [flag("G1221")]
        (calm,), first = guard["cmdblocks"]
        bare = [c for c in first if not c.get("code", "").startswith(CALL)]
        *lines, choice = bare
        assert choice["cmd"] == "cmd_choices" and choice["text0"] == outward
        assert calm == dict(choice, text0=returning)
        sail, decline = choice["cmdblocks"]
        assert not decline and sail[-1]["dest"]["mapid"] == target
        assert all(c["cmd"] == "cmd_showmsg" for c in lines)
        if mid == "M445":
            assert [c["name"] for c in lines] == ["", "Sailor", "Ship's master", ""]
            assert lines[-1]["text"] == SAIL
        else:
            assert len(lines) == 1 and lines[0]["text"].startswith("The water turns.")
        staged = bare.copy()
        for i, name in reversed(tuple(enumerate(CUES[mid]))):
            staged.insert(i, cue(name))
        if first != staged and first != bare:
            raise ValueError(f"Check partial storm witness cues on {mid} #{eid} p{ix}")
        replacements.append((first, bare if undo else staged))
    # The generator can share first-meeting lists across both save histories.
    for current, replacement in replacements:
        current[:] = replacement


def original(room, mid):
    result = deepcopy(room)
    if mid in CUES:
        project(result, mid, True)
    return result


def stage(maps):
    for mid in CUES:
        if mid in maps:
            project(maps[mid], mid, False)
