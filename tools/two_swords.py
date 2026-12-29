"""Seigen's letter and Yasurugi's silent departure in the second clearing."""
from copy import deepcopy
from kudo_staging import code, flag, msg, page, setv, wait

CUE = "::Rokugan.clearingBeat("
PROMPT = "Untie Kakita Yasurugi by the cedar and return the swords."
READY = [flag("G310"), flag("G339"), flag("G312", False)]


def cue(name, pause=0):
    first = code(f'{CUE}"{name}");')
    return [first, wait(pause)] if pause else [first]


def opening(e):
    return e["#6#"]["page"][0]["cmdblock"][0]


def original(room):
    """Recover the complete earlier room, including the empty actor page."""
    prior = deepcopy(room)
    events = prior["event"]
    pages = events["#5#"]["page"]
    if len(pages) == 1:
        return prior
    assert len(pages) == 2 and pages[1]["reqs"] == READY
    event = opening(events)
    assert event["reqs"].pop() == flag("G312", False)
    first, = event["cmdblocks"]
    assert first[-1] == msg(PROMPT)
    second = pages.pop()["cmdblock"]
    assert second[0] == code("::rpgstage.searchpush = 0;")
    first[:] = [c for c in first[:-1] + second[1:]
                if not c.get("code", "").startswith(CUE) and c["cmd"] != "cmd_wait"]
    return prior


def stage(maps):
    if "M204" not in maps:
        return
    e = maps["M204"]["event"]
    adoru, yasurugi = e["#4#"], e["#5#"]
    assert (adoru["mdlid"], yasurugi["mdlid"]) == ("EP471", "EP307")
    assert adoru["reqs0"] == yasurugi["reqs0"] == [flag("G312", False)]
    pages = yasurugi["page"]
    visit = opening(e)
    scenes, = visit["cmdblocks"]
    if len(pages) == 2 and pages[1]["reqs"] == READY:
        if scenes[-1] != msg(PROMPT) or cue("cedar")[0] != scenes[1]:
            raise ValueError("Incomplete clearing event")
        return
    assert len(pages) == 1 and not pages[0]["cmdblock"]
    assert scenes[0] == setv("G339") and scenes[1]["text"].startswith("A clearing.")
    assert "Untie them." in scenes[10]["text"] and scenes[11]["name"] == "Kakita Rensei"
    assert "his sword" in scenes[13]["text"] and scenes[-1] == setv("G312")
    assert len(scenes) in (16, 17) and scenes[14]["text"].startswith("Objective:")
    assert visit["reqs"] == [flag("G339", False), flag("G310")]
    visit["reqs"].append(flag("G312", False))
    # The original latch now also remembers the letter and the order. No
    # inventory adjustment is made for the two men recovering their own steel.
    finish = [code("::rpgstage.searchpush = 0;"), *cue("loosen", 1794), scenes[11],
              *cue("gently", 877), scenes[12], *cue("return", 2377),
              *cue("depart", 2590), scenes[13], *cue("end"), *scenes[14:]]
    pages.append(page(finish, deepcopy(READY), trigger=1))
    scenes[:] = [scenes[0], *cue("cedar", 918), scenes[1],
                 *cue("adoru", 685), *scenes[2:5], *cue("clothes", 965), scenes[5],
                 *cue("seal", 1668), scenes[6], *cue("ink", 816), *scenes[7:9],
                 *cue("eyes", 1739), scenes[9], *cue("order", 841), scenes[10],
                 *cue("end"), msg(PROMPT)]
