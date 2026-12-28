"""The envoys' wing of the Honored Treaty City inn. Each clue is voluntary."""
from copy import deepcopy

from kudo_staging import code, either, event, flag, go, msg, page, setv, wait

MID = "M628"
TITLE = "Honored Treaty City - Envoys' guest house"
STEP = "G1757"
OPEN = [flag("G1730"), flag("G1732", False)]
TAG = "envoy_house"
FLAGS = ("G1712", "G1713", "G1714", "G1725")


def beat(name, ms):
    return [code(f'::Rokugan.envoyBeat("{name}");'), wait(ms)]


def mark(e, caption):
    e.update(memo=TAG, spawndist=5)
    for pg in e["page"]:
        pg["searchtext"] = caption
    return e


def passage():
    latch = "The Council has sealed the envoys' wing."
    closed = page([msg(latch)], None, 1)
    closed["searchtext"] = "Council seal"
    opened = page([either(OPEN, [go(MID, 11., 5.)])], deepcopy(OPEN), 1)
    opened["searchtext"] = "Enter the envoys' wing"
    node = event(4, [17, 2, 22, 2], [closed, opened])
    node.update(spawndist=5, memo=TAG)
    node["mdl"]["r"] = [0, 1., 0, 1.2, 1., .74]
    return node


def clues(town):
    # gen_trial assigns different event numbers during a partial town rebuild.
    found = {}
    for key, node in town.items():
        if node.get("role") != "custom" or len(node.get("page", [])) != 3:
            continue
        for clue in FLAGS:
            if node["page"][1]["reqs"] != OPEN + [flag(clue, False)]:
                continue
            if clue in found or node["page"][2]["reqs"] != OPEN + [flag(clue)]:
                raise ValueError("Review duplicate Phoenix clue " + clue)
            found[clue] = key
    if found and set(found) != set(FLAGS):
        raise ValueError("Incomplete guest-house investigation")
    return found


def extract(town):
    return {clue: town.pop(key) for clue, key in clues(town).items()}


def stage(raw, n, x, z, caption, build):
    node = deepcopy(raw)
    node.update(pos=[x, 2, z, 2], name=f"*custom-{n}")
    pg = node["page"][1]
    pg["cmdblock"] = [either(deepcopy(pg["reqs"]), build(pg["cmdblock"]))]
    return mark(node, caption)


def examine(lines, side):
    # Let either room be first. A repeat in the room already searched never
    # counts as examining the other room, even if we leave or reload here.
    other = "east" if side == 1 else "west"
    direction = msg("Search the " + other + " room across the passage.")
    return [either([flag(STEP, side)], [direction], [
        either([flag(STEP, 0)], [
            *beat("bare", 1510), lines[0], *beat("cold", 1280), lines[1],
            setv(STEP, side), direction
        ], [
            *beat("glass", 1500), *beat("pick", 1530), lines[2],
            *beat("melt", 2060), *beat("palm", 830), *lines[3:], setv(STEP, 0)
        ])
    ])]


def build(base, source):
    room = {k: deepcopy(v) for k, v in base.items() if k != "event"}
    room.update(name=TITLE, size=[44, 64, 34])
    room["camwork"].update(viewport=10.4, hpb=[0, 34, 0], yoffs=.75)
    e = room["event"] = {k: deepcopy(v) for k,v in base["event"].items()
                         if v.get("moveaction") == "rt_follow"}
    if any(f"#{n}#" in e for n in (1, 2, 3, 192, 193, 194, 195)):
        raise ValueError("Review the guest-house escort slots")
    values = [source[key] for key in FLAGS]
    if ([len(node["page"][1]["cmdblock"]) for node in values] != [6, 7, 8, 5] or
        [node["mdlid"] for node in values] != ["CE000"] * 3 + ["EP619"]):
        raise ValueError("Review the envoys' evidence")
    e["#1#"] = mark(event(1, [22, 2, 7.5, 0], [page([go("M935", 8.5, 9.65)], None, 1)]), "Return to the inn")
    e["#1#"]["mdl"]["r"] = [0, 1., .3, 1.3, 1., .78]
    e["#2#"] = event(2, [16, 2, 12, 2], [page([], OPEN, 0)], "EP202")
    e["#2#"].update(reqs0=deepcopy(OPEN), spawndist=5, memo=TAG)
    e["#192#"] = stage(values[0], 192, 22, 17, "Inspect the red marks", lambda c: [
        *beat("seal", 1650), c[0], *beat("red", 1270), c[1], *beat("brush", 1160), *c[2:]
    ])
    e["#193#"] = stage(values[1], 193, 12, 24, "Search the west room", lambda c: examine(c, 1))
    e["#3#"] = stage(values[1], 3, 32, 24, "Search the east room", lambda c: examine(c, 2))
    e["#194#"] = stage(values[2], 194, 14, 12, "Take up the lamp", lambda c: [
        *beat("lamp", 1570), c[0], *beat("raise", 1000), c[1], *beat("lower", 1300),
        *beat("tracks", 2110), c[2], *beat("trail", 1740), c[3], *beat("snow", 1140), *c[4:]
    ])
    e["#195#"] = stage(values[3], 195, 34, 12, "Question Koharu", lambda c: [
        *beat("witness", 1550), c[0], *beat("question", 1050), c[1],
        *beat("reply", 1040), c[2], *beat("match", 921), *c[3:]
    ])
    return room


def retain(mid, fresh, previous):
    if mid == "M935" and previous and previous["event"].get("#4#", {}).get("memo") == TAG:
        if "#4#" in fresh:
            raise ValueError("Review inn passage")
        fresh["#4#"] = deepcopy(previous["event"]["#4#"])


def apply(maps, gvars):
    row = dict(type=2, name="Envoys' first room examined (1 west, 2 east)", defval=0)
    if gvars.setdefault(STEP, row) != row:
        raise ValueError("Occupied " + STEP)
    inn = maps["M935"]["event"]
    town = maps["M285"]["event"]
    links = [int(k.strip("#")) for k,node in town.items() if
             node.get("dest") == dict(evid=1, mapid="M935")]
    if (len(links) != 1 or inn["#1#"]["dest"]["mapid"] != "M285" or
        inn["#2#"]["mdlid"] != "EP339" or inn["#3#"]["mdlid"] != "EP212"):
        raise ValueError("Review the Honored Treaty City inn")
    if "#4#" in inn and inn["#4#"].get("memo") != TAG:
        raise ValueError("Occupied guest-house passage")
    current = maps.get(MID)
    if current is not None and (current.get("name") != TITLE or any(
            current["event"].get(f"#{n}#", {}).get("memo") != TAG for n in (1, 2, 3, 192, 193, 194, 195))):
        raise ValueError("Review " + MID)
    source = extract(town)
    if current is None:
        if not source:
            raise ValueError("Missing original guest-house evidence")
        maps[MID] = build(maps["M338"], source)
    # Generated portals may be renumbered when the town is rebuilt alone.
    inn["#1#"]["dest"]["evid"] = links[0]
    inn.setdefault("#4#", passage())
