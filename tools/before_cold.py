"""A shared meal in the Village of the Wounded Lion after the clear."""
from copy import deepcopy

from kudo_staging import choice, code, either, event, flag, msg, page, setv, wait
from postgame_lion_lines import LINES, MOODS, CHOICES

TAG = "before_cold"
STEP, HEARD, BROWN, MOUNDS, DONE = ("G1681", "G1682", "G1683", "G1684", "G1685")
CARRY, PLACES, SHARED = 1, 2, 3
TABLE = (26.15, 7.86)
GRILL = (34.69, 10.39)
SITES = ((31.32, 10.11), (19.53, 8.30))
SNOW_TRAY = (18.13, 8.30)  # Clear Mosuke’s old post once he goes back.
ELDER = tuple((x - .71, z + .1) for x, z in SITES)
KITE = tuple((x + .65, z + .1) for x, z in SITES)


def lines(key):
    turns = []
    assert len(LINES[key]) == len(MOODS[key])
    for (who, text), mood in zip(LINES[key], MOODS[key]):
        row = msg(text, who)
        if mood:
            row["emo"] = mood
        turns.append(row)
    return turns


def beat(name, duration):
    return [code(f'::Rokugan.supperBeat("{name}");'), wait(duration)]


def decision(key, *branches):
    labels = CHOICES[key]
    assert len(branches) == len(labels)
    c = choice(labels[0], branches[0], labels[1], branches[1])
    if len(labels) == 3:
        c["text2"] = labels[2]
        c["cmdblocks"].append(branches[2])
    return c


def progress(n):
    return [setv(STEP, n), code("::Rokugan.supperHint();")]


def tie(key):
    a, b = lines(key)
    return [a, *beat("knot", 1680), b, *beat("twice", 1220)]


def stall():
    return [
        *beat("tray", 800),
        either([flag(HEARD)], lines("offer_repeat"), [*lines("offer"), setv(HEARD)]),
        decision("offer", [
            either([flag("G1327")], [
                either([flag("G1112")], tie("knot_told"), tie("knot_quiet"))], tie("knot_away")),
            *lines("accept"), *beat("take", 1460),
            either([flag("G1244", 0)], [setv("G1244", 19)]), *progress(CARRY)
        ], lines("decline"))
    ]


def fire():
    a, b, c, d, e = lines("warm")
    return [
        either([flag(BROWN)], [*beat("reheat", 1330), *lines("warm_repeat")], [
            *beat("bring", 1740), a, *beat("toast", 2210), b, *beat("choose", 700), c, d, e]),
        decision("place",
                 [*lines("fire"), *beat("fetch", 1630), setv(MOUNDS, False), *progress(PLACES)],
                 [*lines("mounds"), *beat("pack", 1520), setv(MOUNDS), *progress(PLACES)],
                 [*lines("pause"), *beat("cool", 1080), setv(BROWN), code("::Rokugan.supperHint();")])
    ]


def eat(place):
    a, b = lines("arrive_" + place)
    c, d, e = lines("share_" + place)
    return [
        *beat("place", 1710), a, b, *beat("split", 2010),
        c, *beat("pass", 1530), d, e, *beat("eat", 2640), *progress(SHARED)
    ]


def last():
    return [
        *beat("after", 720),
        either([flag("G1114")], lines("living"), lines("offering")),
        *lines("reward"), *beat("gift", 1510),
        either([flag(DONE, False)], [
            code("W = ::Rokugan.stowRiceOverflow();"),
            dict(cmd="cmd_itemop", op=0, itemid="I439", num=2, LV=1),
            setv(DONE), setv(STEP, 0),
            either([flag("G1244", 19)], [setv("G1244", 0)]),
            either([flag("W")], [
                code('::Rokugan.hudNotice("Two Rice Cakes. The extra went into storage.",6500);')
            ], [code('::Rokugan.hudNotice("Before They Go Cold complete. Two Rice Cakes.",6500);')])
        ])
    ]


def apply(maps, gvars):
    for var, label in ((STEP, "Supper for Mosuke"), (HEARD, "Hanae's offer"),
                       (BROWN, "A pause at the pan"), (MOUNDS, "A place at the mounds"),
                       (DONE, "Before They Go Cold complete")):
        row = dict(name=label, type=2 if var == STEP else 1, defval=0 if var == STEP else False)
        if gvars.setdefault(var, row) != row:
            raise ValueError("Inspect " + var)
    rows = maps["M430"]["event"]
    # The light has no action. Its default metre-wide ghost catches every
    # ray to the campfire. Keep the light and give it a box above the fire.
    glow = rows["#7#"]
    shape = {"r": [0, 2.5, 0, .02, .02, .02]}
    if (glow.get("role") != "light" or rows["#6#"].get("mdlid") != "EP355"
            or glow.setdefault("mdl", shape) != shape):
        raise ValueError("Check M430 hearth and light")
    for n, expected, limit in [(18, "EP1146", PLACES), (20, "EP333", CARRY)]:
        old = rows[f"#{n}#"]
        if old["mdlid"] != expected:
            raise ValueError(f"Check M430 #{n}")
        # selectPage also reads individual pages. Both guards lapse on return.
        guard = flag(STEP, limit, "<")
        for record, key in [(old, "reqs0")] + [(p, "reqs") for p in old.get("page", [])]:
            if guard not in (record.get(key) or []):
                record[key] = (record.get(key) or []) + [guard]
    opened = [flag("G1207"), flag("G1116")]
    active = [*opened, flag(DONE, False)]

    def put(n, pos, model, guards, stages=None, radius=.43, facing=2):
        slot = f"#{n}#"
        if slot in rows and rows[slot].get("memo") != TAG:
            raise ValueError("Occupied M430 " + slot)
        pages = []
        for cond, trigger, label, turns in stages or [([], 0, "", [])]:
            tests = deepcopy(guards + cond)
            p = page([either(deepcopy(tests), turns)] if turns else [], tests, trigger)
            if label:
                p["searchtext"] = label
            pages.append(p)
        node = event(n, [pos[0]*2, 4, pos[1]*2, facing], pages, model)
        if model == "CE000":
            node["mdl"]["r"] = [0, .73, 0, radius, .8, .38]
        node.update(memo=TAG, spawndist=5, reqs0=deepcopy(guards))
        rows[slot] = node

    put(148, TABLE, "CE000", active+[flag(STEP, 0)], [([], 1, "The spare tray", stall())])
    put(149, GRILL, "CE000", active+[flag(STEP, CARRY)], [([], 1, "Warm the rice cake", fire())])
    for i, place in enumerate(("fire", "mounds")):
        side = flag(MOUNDS, bool(i))
        put(150+i, SITES[i], "CE000", opened+[side], [
            ([flag(DONE, False), flag(STEP, PLACES)], 1, "Set a place" if not i else "Unwrap the tray", eat(place)),
            ([flag(DONE)], 1, "The supper tray", lines(place+"_done"))])
        put(152+i, ELDER[i], "EP1146", active+[side, flag(STEP, PLACES, ">=")], [
            ([], 0, "", []), ([flag(STEP, SHARED)], 2, "Old Mosuke", last())])
    put(154, KITE[0], "EP333", active+[flag(STEP, CARRY, ">="), flag(MOUNDS, False)])
    put(155, KITE[1], "EP333", active+[flag(STEP, PLACES, ">="), flag(MOUNDS)])
    put(156, (26.87, 8.01), "EP1141",
        active+[flag(STEP, PLACES, "<"), flag("G1361", False)])
