"""Testimony behind the memorial halls, at the inn and out of the pilgrim's earshot.

The trial still reads E06/P11, E07 and P12 independently. Returning the inn book
and following Gendo are optional, even after the player has begun those visits.
"""
from copy import deepcopy

from kudo_staging import choice, code, either, event, flag, msg, page, setv, wait

TAG = "lake_witnesses"
OPEN = [flag("G1730"), flag("G1732", False)]
BOOK, LAKE = "G1758", "G1759"
TOMI, INN, GREY = "G1716", "G1717", "G1718"
BOOK_TIP = "The keeper has put the tab book on the low table to the west."
SHORE_TIP = "Walk south from the inn. Join Gendo at the water's edge."
PLACEMENTS = {TOMI: ("EP379", 9), INN: ("EP339", 8), GREY: ("EP626", 7)}


def beat(name, ms):
    return [code(f'::Rokugan.lakeBeat("{name}");'), wait(ms)]


def original(town, key):
    found = []
    for slot, obj in town.items():
        pages = obj.get("page") or []
        if obj.get("role") != "custom" or len(pages) != 3:
            continue
        if pages[1]["reqs"] != OPEN + [flag(key, False)]:
            continue
        model, n = PLACEMENTS[key]
        # gen_trial supplies the original witness, before the in-game clock gloss.
        # Preserve the current narration on either kind of rebuild.
        c = pages[1]["cmdblock"]
        if (key == INN and len(c) == 7 and c[4] == setv(INN)
                and "The envoys died at the Rat." in c[3].get("text", "")):
            c.insert(4, msg("The hours of the night are named for beasts. The Dog is evening, "
                            "the Rat is midnight, and the Ox comes after."))
        if (pages[2]["reqs"] != OPEN + [flag(key)] or obj.get("mdlid") != model
                or len(pages[1]["cmdblock"]) != n or obj.get("reqs0") != OPEN[:1]):
            raise ValueError("Review " + key + " before placing the witness")
        found.append(slot)
    if len(found) > 1:
        raise ValueError("Duplicate city testimony " + key)
    return found[0] if found else None


def source(town, key):
    slot = original(town, key)
    if not slot:
        raise ValueError("Missing trial point for " + key)
    return slot


def spot(n, pos, guards, label, rows):
    pg = page([either(deepcopy(guards), rows)], deepcopy(guards), 1)
    pg.update(searchtext=label)
    obj = event(n, pos, [pg])
    obj.update(reqs0=deepcopy(guards), memo=TAG, spawndist=5)
    obj["mdl"]["r"] = [0, 1., 0, .62, 1., .50]
    return obj


def tomi(obj):
    obj.update(memo=TAG, pos=[27, 4, 44, 2])
    pg = obj["page"][1]
    c = pg["cmdblock"]
    pg["cmdblock"] = [either(deepcopy(pg["reqs"]), [
        *beat("rinse", 1660), c[0], *beat("hands", 1250), c[1],
        *beat("cloth", 1700), c[2], *beat("basin", 1360), c[3],
        *beat("bow", 1430), *c[4:]
    ])]


def pilgrim(obj, town):
    obj.update(memo=TAG)
    pg = obj["page"][1]
    c = pg["cmdblock"]
    pg["cmdblock"] = [either(deepcopy(pg["reqs"]), [
        either([flag(LAKE)], [msg(SHORE_TIP)], [
            *beat("prayer", 1610), c[0], *beat("eyes", 770), c[1],
            *beat("smile", 1100), c[2], *beat("leave", 3040),
            setv(LAKE), msg(SHORE_TIP)
        ])
    ])]
    town["#202#"] = spot(202, [90.8, 4, 14.5, 2], pg["reqs"] + [flag(LAKE)],
                         "Hear Gendo", [*beat("aside", 1570), *c[3:], setv(LAKE, False)])


def keeper(inn, obj):
    # Preserve the public hotel on #2. Serve guests at that same desk,
    # but ask to see the accounts at the brush pot on its western end.
    first, again = obj["page"][1:3]
    c = first["cmdblock"]
    call = spot(5, [14.5, 2, 15.5, 2], OPEN, "Ask about lantern night", [
        either([flag(INN)], again["cmdblock"], [
            either([flag(BOOK)], [msg(BOOK_TIP)], [
                *beat("keeper", 1210), c[0], *beat("ask", 1110), c[1],
                *beat("carry", 1940), *beat("set", 1260), *beat("back", 1400),
                setv(BOOK), msg(BOOK_TIP)
            ])
        ])
    ])
    # Former street label remains available after the hearing is called.
    call["reqs0"] = deepcopy(obj["reqs0"])
    call["page"].insert(0, dict(obj["page"][0], trigger=1, searchtext="The lake inn"))
    call["mdl"]["r"] = [0, 1., 0, .43, 1., .43]
    inn["#5#"] = call
    read = [*beat("open", 1740), *beat("entries", 1340), c[2],
            *beat("rat", 1390), c[3], *beat("hours", 1200), c[4],
            *beat("shut", 1090), *c[5:], setv(BOOK, False)]
    inn["#6#"] = spot(6, [10, 2, 18, 2], first["reqs"] + [flag(BOOK)],
                      "Tab book", [choice("Read the lantern-night entries.", read, "Leave the book here.")])


def retain(mid, fresh, previous):
    if not previous or mid not in ("M285", "M935"):
        return
    old = previous["event"]
    if mid == "M935":
        if old.get("#5#", {}).get("memo") != TAG:
            return
        for slot in ("#5#", "#6#"):
            if slot in fresh or old.get(slot, {}).get("memo") != TAG:
                raise ValueError("Review the inn's tab book")
            fresh[slot] = deepcopy(old[slot])
    elif old.get("#202#", {}).get("memo") == TAG:
        if "#202#" in fresh:
            raise ValueError("Occupied Gendo handoff")
        for key, model in ((TOMI, "EP379"), (GREY, "EP626")):
            src = [e for e in old.values() if e.get("memo") == TAG and e.get("mdlid") == model]
            if len(src) != 1:
                raise ValueError("Review " + model + " before rebuilding the city")
            n = source(fresh, key)
            fresh[n] = dict(deepcopy(src[0]), name=fresh[n]["name"])
        fresh["#202#"] = deepcopy(old["#202#"])


def apply(maps, gvars):
    for k, name in [(BOOK, "Lake inn: tab book on the low table"), (LAKE, "Gendo: waiting at the lake")]:
        row = dict(type=1, name=name, defval=False)
        if gvars.setdefault(k, row) != row:
            raise ValueError("Occupied " + k)
    inn = maps["M935"]["event"]
    town = maps["M285"]["event"]
    if inn["#2#"].get("role") != "hotel" or inn["#2#"].get("mdlid") != "EP339":
        raise ValueError("Review the keeper before staging the ledger")
    if "#202#" in town:
        if town["#202#"].get("memo") != TAG:
            raise ValueError("Occupied city shore")
    else:
        tomi(town[source(town, TOMI)])
        pilgrim(town[source(town, GREY)], town)
    street = original(town, INN)
    if "#5#" in inn or "#6#" in inn:
        if any(inn.get(n, {}).get("memo") != TAG for n in ("#5#", "#6#")):
            raise ValueError("Review inn slots 5 and 6")
        if street:
            del town[street]
    elif street:
        keeper(inn, town.pop(street))
    else:
        raise ValueError("No prior inn investigation to preserve")
