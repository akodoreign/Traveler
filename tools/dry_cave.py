"""Stich'Kik waits at the Shinomen stake for the scout to release him."""
from copy import deepcopy

from kudo_staging import code, either, flag, msg, page, setv, wait

CUE = "::Rokugan.dryCave("
PROMPT = "Cut the rope at the stake beside Stich'Kik."
PENDING = "G1695"
OFFER = [flag("G1178", False), flag(PENDING, False)]
READY = [flag("G1178", False), flag(PENDING)]
ROAD = [flag(name, False) for name in ("G1184", "G1187", "G1190", "G1197")]
ROAD.append(flag("G1227", 176, "<="))


def beat(name, pause=0):
    action = code(f'{CUE}"{name}");')
    return [action, wait(pause)] if pause else [action]


def intro(events):
    return events["#5#"]["page"][0]["cmdblock"][0]


def clear(rows):
    out = []
    i = 0
    while i < len(rows):
        c = rows[i]
        i += 1
        if c.get("code", "").startswith(CUE):
            if i < len(rows) and rows[i]["cmd"] == "cmd_wait":
                i += 1
        else:
            for part in c.get("cmdblocks", []):
                part[:] = clear(part)
            out.append(c)
    return out


def original(room):
    before = deepcopy(room)
    events = before["event"]
    pages = events["#3#"]["page"]
    if len(pages) == 1:
        return before
    action = pages.pop()
    x, y, z, d = events["#3#"]["pos"]
    assert d == 0
    events["#3#"]["pos"] = [round(x + .72), y, z + .5, 1]
    assert action["reqs"] == READY
    outer = intro(events)
    assert outer["reqs"] == OFFER
    outer["reqs"] = OFFER[:1]
    head = clear(outer["cmdblocks"][0])
    assert head[-2:] == [setv(PENDING), msg(PROMPT)]
    tail = clear(action["cmdblock"])
    assert tail[0] == code("::rpgstage.searchpush = 0;")
    assert tail[2:4] == [setv("G1178"), setv(PENDING, False)]
    gate = tail.pop()
    assert gate["reqs"] == ROAD
    outer["cmdblocks"][0] = [tail[2], *head[:-2], tail[1], *tail[4:], *gate["cmdblocks"][0]]
    return before


def stage(maps):
    if "M446" not in maps:
        return
    events = maps["M446"]["event"]
    guide = events["#3#"]
    outer = intro(events)
    if outer["reqs"] == OFFER:
        assert guide["page"][-1]["reqs"] == READY
        assert outer["cmdblocks"][0][-1] == msg(PROMPT)
        return
    assert guide["mdlid"] == "EP357" and guide["reqs0"] == OFFER[:1]
    assert len(guide["page"]) == 1 and guide["page"][0]["trigger"] == 0
    assert outer["reqs"] == OFFER[:1]
    # The raw generator shares its choice branches with the complete story.
    rows = deepcopy(outer["cmdblocks"][0])
    assert rows[0] == setv("G1178")
    first = next(i for i, c in enumerate(rows) if c["cmd"] == "cmd_if")
    meet, choice, cut, story, lead = rows[first:first + 5]
    objective = rows[first + 5:]
    assert meet["reqs"] == story["reqs"] == [flag("G051")]
    assert choice["text1"] == '"Agree to his terms."'
    assert cut["text"] == "Natsuko cuts the rope."
    assert objective[0]["text"].startswith("Objective:")
    if len(objective) > 1:
        assert objective[1]["lvar"] == "G1227" and objective[1]["rvar"] == 177
    squeak = meet["cmdblocks"][0]
    squeak[:0] = beat("rush", 1675)
    squeak[3:3] = beat("eggs", 818)
    other = choice["cmdblocks"][1]
    other[:0] = beat("refuse", 972)
    story["cmdblocks"][0][:0] = beat("friends", 1417)
    story["cmdblocks"][1][:0] = beat("cave", 1312)
    outer["reqs"] = deepcopy(OFFER)
    outer["cmdblocks"][0] = [
        *beat("green", 998), rows[1], *beat("bound", 1511), rows[2],
        *beat("plead", 1015), *rows[3:6], *beat("small", 1120), rows[6],
        *beat("why", 798), rows[7], *beat("again", 1097), *rows[8:first], meet,
        *beat("answer", 802), choice, *beat("end"), setv(PENDING), msg(PROMPT),
    ]
    # The follower is created by G1178. Release at the cut, never on first approach.
    tail = [
        code("::rpgstage.searchpush = 0;"), *beat("kneel", 1180),
        *beat("cut", 1298), cut, rows[0], setv(PENDING, False),
        story, *beat("forest", 1836), lead, *beat("end"), either(deepcopy(ROAD), objective),
    ]
    x, y, z, d = guide["pos"]
    assert d == 1 and guide["flags"] == 1
    # Stand alongside the western face, with the long tail clear of the corner.
    guide["pos"] = [round(x - .72, 2), y, z - .5, 0]
    guide["page"].append(page(tail, deepcopy(READY), trigger=1))


def markers(beats):
    # Both parts of the rescue replace a single local objective. A later
    # stretch must still win by distance if the player walked past the post.
    for row in beats:
        if row[0] != "M446":
            continue
        names = {r[0] for r in row[3]}
        if names != {"G1178", PENDING}:
            continue
        row[3] = sorted(row[3], key=lambda r: r[0] != PENDING)
        if row[3][0][2] is False and row[4:] == ["opener"]:
            row.pop()
        row[3].extend([r["lvar"], r["op"], r["rvar"]] for r in ROAD)
