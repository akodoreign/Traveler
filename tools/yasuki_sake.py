"""The scalding cup, a move to Masakazu by the ring and the supposed relics."""
from copy import deepcopy
from kudo_staging import code, flag, msg, page, setv, wait

CUE = "::Rokugan.yasukiBeat("
PROMPT = "Speak to Hida Masakazu by the sumai ring."
LATE = (352, 379, 358, 361, 362, 385, 434, 1207)
FRESH = [flag("G378", False), flag("G377")]
READY = [flag("G351", False), flag("G377"), flag("G378")]
BEFORE_REPORT = [flag(f"G{n}", False) for n in LATE]


def cue(key, pause=0):
    first = code(f'{CUE}"{key}");')
    return [first, wait(pause)] if pause else [first]


def texts(rows):
    return [r for r in rows if r["cmd"] != "cmd_wait" and not r.get("code", "").startswith(CUE)]


def original(room):
    """Remove only our scene cues and reassemble the original audience."""
    prior = deepcopy(room)
    e = prior["event"]
    pages = e["#3#"]["page"]
    if len(pages) == 1:
        return prior
    second = pages.pop()
    assert second["reqs"] == READY + BEFORE_REPORT
    assert second["cmdblock"][0] == code("::rpgstage.searchpush = 0;")
    assert e["#4#"]["reqs0"] == [flag("G351", False)]
    e["#4#"]["reqs0"] = None
    start = e["#7#"]["page"][1]
    opening = start["cmdblock"][0]
    assert start["reqs"] == opening["reqs"] == FRESH + READY[:1] + BEFORE_REPORT
    start["reqs"] = deepcopy(FRESH)
    opening["reqs"] = deepcopy(FRESH)
    first, = opening["cmdblocks"]
    assert first[-1] == msg(PROMPT)
    first[:] = texts(first[:-1] + second["cmdblock"][1:])
    first[7]["cmdblocks"] = [texts(block) for block in first[7]["cmdblocks"]]
    return prior


def stage(maps):
    if "M219" not in maps:
        return
    e = maps["M219"]["event"]
    assert [e[f"#{n}#"]["mdlid"] for n in (3,4,5,6,8)] == ["EP480","EP484","EP479","EP481","EP484"]
    opening = e["#7#"]["page"][1]
    action, = opening["cmdblock"]
    first, = action["cmdblocks"]
    chuto = e["#4#"]
    pages = e["#3#"]["page"]
    if len(pages) == 2 and pages[1]["reqs"] == READY + BEFORE_REPORT:
        if first[-1] != msg(PROMPT) or chuto["reqs0"] != READY[:1]:
            raise ValueError("Incomplete hall scene")
        return
    assert opening["reqs"] == action["reqs"] == FRESH
    assert len(pages) == 1 and not pages[0]["cmdblock"]
    assert not chuto["reqs0"] and e["#8#"]["reqs0"] == [flag("G351")]
    assert len(first) in (12,13) and first[0] == setv("G378")
    assert "Hida generals" in first[1]["text"] and "scalding" in first[2]["text"]
    assert "P100" in first[3]["code"] and first[3] == first[6]
    assert "shoving" in first[5]["text"] and first[7]["cmd"] == "cmd_if"
    assert "relics" in first[8]["text"] and first[10] == setv("G351")
    assert first[11]["text"].startswith("Objective:")
    pin, belt = first[7]["cmdblocks"]
    assert pin[0]["name"] == "Hiruma Natsuko" and "sawdust" in belt[0]["text"]
    # A companion can be in another position when the party returns to the
    # ring. Preserve the two independent checks against the current roster.
    pin[:] = [*cue("pin", 1645), pin[0], *cue("admit", 673), *pin[1:]]
    belt[:] = [*cue("belt", 1060), *cue("throw", 1398), *cue("rise", 987),
               belt[0], *cue("admit", 673), *belt[1:]]
    opening["reqs"] = deepcopy(FRESH + READY[:1] + BEFORE_REPORT)
    action["reqs"] = deepcopy(opening["reqs"])
    chuto["reqs0"] = deepcopy(READY[:1])
    other = [code("::rpgstage.searchpush = 0;"), *cue("ring", 754),
             *first[6:8], *cue("relics", 1451), first[8], *cue("envy", 995),
             first[9], *cue("end"), *first[10:]]
    pages.append(page(other, deepcopy(READY + BEFORE_REPORT), trigger=1))
    first[:] = [first[0], *cue("hall", 385), first[1], *cue("cup", 1870),
                first[2], *cue("wince", 641), *first[3:5], *cue("shove", 1879),
                first[5], *cue("end"), msg(PROMPT)]
