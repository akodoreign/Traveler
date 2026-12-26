"""Unfold the Crane's interrogation at the boathouse and his evening escape."""
from copy import deepcopy

from kanemori_proposal import pose
from kudo_staging import actor, code, event, flag, obj, page, setv, wait
from poisoned_tea import add, timed

OBJECTIVES = (
    "Question Kakita Kumpei among the nets in the boathouse.",
    "Check the tide tables on the low table beside the nets.",
    "Go back to Kumpei and decide what to tell him.",
    "Watch the shore below the boathouse from 6 pm to midnight.",
)
FLAGS = {
    "G1815": "Silk: reached the boathouse",
    "G1816": "Silk: saw paint on Kumpei's hands",
    "G1817": "Silk: checked the tide tables",
    "G1818": "Silk: Kumpei left his paint box behind",
    "G1819": "Silk: watching the shore for Kumpei",
    "G1820": "Silk: Kumpei running to his boat",
}
HERE = [flag("G722"), flag("G723", False)]
WATCH = HERE + [flag("G1819")]


def retain(fresh, prior):
    """Keep the moved ending during a street-only rebuild."""
    if not prior or "G1820" not in str(prior.get("#185#")):
        return
    for n in ("#185#", "#186#"):
        add(fresh, deepcopy(prior[n]))


def move(n, x, z, ms):
    return [code(f"::Rokugan.sceneWalk({n}, {x}, {z}, {ms/1000.});"), wait(ms+85)]


def house(events, src):
    artist = events["#3#"]
    artist["pos"][3] = 2
    artist["reqs0"] = [flag("G723", False), flag("G1818", False)]
    entry = events["#4#"]["page"][1]
    entry["reqs"] = HERE + [flag("G1815", False)]
    entry["cmdblock"] = [setv("G1815"), obj(311)]
    # The paint box and key item are optional. The last page suppresses
    # premature pickup without changing a completed or pre-patch G736 save.
    events["#5#"]["page"].append(page([], HERE + [flag("G1818", False),
                                                 flag("G736", False)], 0))
    approach = [code("::Rokugan.faceKumpei();"), wait(735), pose(0, "stand")]
    intro = [*approach, src[1], pose(3, "t_greet"), src[2], src[3],
             code('::Rokugan.boathouseBeat("hands");'), wait(1230),
             src[4], setv("G1816"), obj(312)]
    tide = [pose(0, "t_squat"), wait(680), *src[5:8],
            pose(0, "stand"), setv("G1817"), obj(313)]
    add(events, event(186, [20, 2, 15, 2], [page(tide,
        HERE + [flag("G1816"), flag("G1817", False)])]))

    decision = deepcopy(src[8])
    blame, follow = decision["cmdblocks"]
    if blame[0] != setv("G724") or follow[0] != setv("G725"):
        raise ValueError("Review the two answers to Kumpei")
    leave = [*move(3, 4.74, 7.62, 1140), *move(3, 4.28, 6.44, 540), setv("G1818")]
    decision["cmdblocks"] = [
        [*blame[:3], wait(550), *move(187, 5.84, 6.55, 800), pose(187, "t_call"),
         blame[3], *deepcopy(leave), *blame[4:]],
        [*follow[:2], pose(3, "t_greet"), wait(520), *leave, *follow[2:]]]
    add(events, event(185, [15, 2, 15, 2], [
        page(intro, HERE + [flag("G1815"), flag("G1816", False)]),
        page([*deepcopy(approach), decision, setv("G1819"), obj(314)],
             HERE + [flag("G1817"), flag("G1819", False)])]))
    # Accusation brings in the captain. If Yosai was left at the inn,
    # give his reply a single on-screen speaker on the quiet route.
    add(events, actor(187, [9, 2, 13, 3], "EP591",
                      HERE + [flag("G724"), flag("G1819", False)]))
    add(events, actor(188, [12, 2, 13, 1], "EP309", HERE + [
        flag("G725"), flag("G1352", False), flag("G1819", False)]))


def shore(events, src):
    escape = [
        setv("G1820"), wait(510), *move(186, 60.46, 6.89, 1040),
        code('::Rokugan.kumpeiBoard(false);'), wait(1220),
        code('::Rokugan.kumpeiBoard(true);'), wait(850),
        pose(186, "t_squat"), wait(430),
        code('::Rokugan.kumpeiCastOff();'), wait(2170),
        dict(src[9], rtKeepClock=True), wait(810), *src[10:]]
    contact = timed("::Rokugan.clock.hour() >= 18.", "18.0",
                    "Watch the shore until 6 pm.", escape)
    add(events, event(185, [123, 4, 14, 2], [page(contact, WATCH)]))
    add(events, actor(186, [121, 4, 19, 2], "EP595", WATCH + [flag("G1820")]))


def apply(maps, gvars):
    for key, label in FLAGS.items():
        row = dict(defval=False, name=label, type=1)
        if gvars.setdefault(key, row) != row:
            raise ValueError("Review boathouse flag " + key)
    room, street = (maps[m]["event"] for m in ("M313", "M304"))
    entry = room["#4#"]["page"][1]
    moved = "G1820" in str(street.get("#185#"))
    if flag("G1815", False) in entry["reqs"]:
        if not moved:
            raise ValueError("Retain the evening watch when rebuilding M304")
        return
    src = entry["cmdblock"][0]["cmdblocks"][0]
    if (len(src) != 13 or src[10] != setv("G723") or src[-1].get("rvar") != 91
            or room["#3#"]["mdlid"] != "EP595"):
        raise ValueError("Review the interrogation at the boathouse")
    if not moved:
        shore(street, src)
    house(room, src)
