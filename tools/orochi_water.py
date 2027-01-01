"""First night and retry at the rail. Keep X173 and its result contiguous."""
# M464 terrain rebuild note for build_night_water.py / night_water_scenery.rig.
# The three nwa_fiber stays currently end in air. Add deck fittings under their
# existing (x, z, y) endpoints (20.34, 12.76, 2.68), (32.26, 12.70, 2.69)
# and (29.28, 7.13, 2.61), or lead each free end to a rail stanchion.
# Deck y is 2.0132. Keep the forward post at (32.5, 6.0) clear for EP198.
# Check the joins in both deep_muster_storm810 and deep_muster_challenge946.
from copy import deepcopy
from kudo_staging import code, flag


def cue(name):
    return code('::Rokugan.orochiWater("' + name + '");')


def routes(room):
    events = room["event"]
    first = events["#2#"]["page"][1]["cmdblock"][0]["cmdblocks"][0]
    retry = events["#3#"]["page"][0]["cmdblock"][1]["cmdblocks"][0]
    return first, retry


def original(room):
    clean = deepcopy(room)
    for route in routes(clean):
        win = route[-1]["cmdblocks"][0]
        restored = []
        for c in win:
            if c.get("reqs") == [flag("G1222")]:
                restored.extend(c["cmdblocks"][1])
            else:
                restored.append(c)
        win[:] = restored
        for block in [route, *route[-1]["cmdblocks"]]:
            block[:] = [c for c in block if not c.get("code", "").startswith("::Rokugan.orochiWater(")]
    return clean


def stage(maps):
    if "M464" not in maps:
        return
    room = maps["M464"]
    first, retry = routes(room)
    if first[1] == cue("storm"):
        assert retry[0] == cue("call")
        return
    assert first[0]["lvar"] == "G1220" and first[-2:] == retry
    assert retry[0]["gid"] == 173 and retry[0]["losefunc"] == 1
    assert "sea stands up" in first[2]["text"] and first[-5]["name"] == "Sayo"
    # gen_maps shares the battle and nested result commands between the two
    # lists before serialisation. Break that alias before inserting any cues.
    first[-2:] = deepcopy(first[-2:])
    retry[:] = deepcopy(retry)
    for route in first, retry:
        win, loss = route[-1]["cmdblocks"]
        assert win[3]["itemid"] == "A139" and win[6]["amount"] == 20000
        assert win[10]["lvar"] == "G1221" and len(loss) == 1
        # E607's surrender rule sets G1222 only for a fatal strike. A broken
        # scale and the Crane chest surface together with no living speaker.
        def salvage(key, living):
            return dict(cmd="cmd_if", reqs=[flag("G1222")], cmdblocks=[[cue(key)], living])

        win[:] = [
            salvage("wreck", [cue("rail"), win[0], cue("enough"), win[1],
                              cue("scale"), win[2]]),
            cue("given"), *win[3:5],
            salvage("salvage", [cue("chest"), win[5]]),
            cue("landed"), *win[6:8],
            salvage("still", [cue("sink"), win[8]]),
            cue("home"), win[9], cue("end"), *win[10:],
        ]
        loss[:] = [cue("patience"), *loss, cue("end")]
    sayo = len(first) - 5
    for i, key in reversed(((1, "storm"), (2, "rise"), (3, "watch"), (sayo, "sayo"),
                            (sayo + 1, "challenge"), (len(first) - 2, "end"))):
        first.insert(i, cue(key))
    retry[:0] = [cue("call"), cue("end")]
