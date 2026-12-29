"""Walk into Sanae's suite before hearing what the archives have to hide."""
from copy import deepcopy

from crane_camp import access, CLEAR
from kudo_staging import code, flag, msg, page, setv, wait


DESC = {"type": 2, "defval": 0, "name": "Kakita: invited upstairs for tea with Sanae"}
HOST = [flag("G417", False), flag("G434", False), flag("G403")]
OWED = [*HOST, flag("G1633", 1)]
HERE = [flag("G417"), flag("G426", False), flag("G434", False)]
BRING = "Bring Kakita Rensei to speak with Lady Sanae."
GUIDE = "Join Lady Sanae for tea in her rooms."
RETURN = "Lady Sanae is still waiting for you."


def beat(name, ms=0):
    return [code(f'::Rokugan.redSeal("{name}");')] + ([wait(ms)] if ms else [])


def stage(maps, variables):
    if "M228" not in maps or "M507" not in maps:
        return
    if variables.setdefault("G1633", dict(DESC)) != DESC:
        raise ValueError("Check reservation for the Doji audience")
    guard = maps["M228"]["event"]["#3#"]
    room = maps["M507"]["event"]
    gate, desk, stair = guard["page"], room["#15#"], room["#2#"]
    if len(gate) == 7:
        if (gate[3]["reqs"] != OWED or desk["page"][4]["reqs"] != OWED
                or stair.get("reqs0") != [flag("G1633", 0)]
                or beat("cups")[0] not in desk["page"][4]["cmdblock"]):
            raise ValueError("The Doji invitation changed")
        return
    if (len(gate) != 3 or guard.get("mdlid") != "EP551"
            or len(desk["page"]) != 4 or desk["reqs0"] != HERE
            or stair.get("reqs0") or stair["dest"] != {"mapid": "M508", "evid": 3}):
        raise ValueError("Review the gate, writing desk and archive staircase")
    menu = gate[1]["cmdblock"][-1]
    audience, decline = menu["cmdblocks"]
    move = audience[-1]
    if (menu["text0"] != "Go in." or decline or move["dest"]["mapid"] != "M507"
            or audience[11] != setv("G417") or "Doji Nashiko" not in audience[5]["text"]):
        raise ValueError("Review the tea conversation before moving it")
    # An interrupted walk can be resumed at the gate without repeating the
    # chapter credit, recommended level or invitation.
    gate[1]["cmdblock"].insert(-1, CLEAR)
    gate[2]["cmdblock"].append(CLEAR)
    again = deepcopy(menu)
    again["cmdblocks"][0] = [CLEAR, deepcopy(move)]
    gate.append(page([msg(RETURN), CLEAR, again], deepcopy(OWED), 2))
    menu["cmdblocks"][0] = [setv("G1633", 1), msg(GUIDE), CLEAR, deepcopy(move)]
    for tests, text in (
            ([flag("G403", False)], "The court is closed."),
            (HOST, "Bring Kakita Rensei for the audience with Lady Sanae."),
            ([flag("G417")], "The way up to the keep is open.")):
        gate.append(page([msg(text), CLEAR], [*deepcopy(tests), flag("G1321", False)], 2))
    # The ordinary suite pages still test G417 on each page. Only this
    # conversation is available beforehand. Keep the stair back down free.
    desk["reqs0"] = deepcopy(HERE[1:])
    c = audience
    pending = [
        *access(BRING), CLEAR, *beat("cups", 1655), c[0], *beat("firstFace", 562), c[1],
        *beat("secondFace", 732), c[2], *beat("clan", 405), c[3], *beat("taken", 380), c[4],
        *beat("history", 815), c[5], c[6], *beat("edict", 635), c[7], c[8],
        *beat("obey", 1010), c[9], *beat("bury", 578), c[10], *beat("release"),
        CLEAR, setv("G1633", 0), *c[11:],
    ]
    desk["page"].append(page(pending, deepcopy(OWED), 1))
    stair["reqs0"] = [flag("G1633", 0)]


def before_tea(maps):
    """Reconstruct the original fields for the cue and room tests."""
    guard = deepcopy(maps["M228"]["event"]["#3#"])
    desk = deepcopy(maps["M507"]["event"]["#15#"])
    if len(guard["page"]) == 7:
        del guard["page"][3:]
        assert guard["page"][2]["cmdblock"].pop() == CLEAR
        c = desk["page"].pop()["cmdblock"]
        end = c.index(setv("G417"))
        rest = [cmd for cmd in c[3:end] if cmd["cmd"] == "cmd_showmsg"] + c[end:]
        block = guard["page"][1]["cmdblock"]
        assert block.pop(-2) == CLEAR
        block[-1]["cmdblocks"][0] = rest
        desk["reqs0"] = deepcopy(HERE)
    return guard, desk


def save_order(maps, mid, events):
    """Visit the moved rest once, in its original place among all saves.

    Shallow copies preserve the command lists edited by resume_pass.
    """
    if mid not in ("M228", "M507") or "M228" not in maps or "M507" not in maps:
        return events
    desk = maps["M507"]["event"].get("#15#", {})
    pages = desk.get("page", [])
    if len(pages) != 5 or pages[4].get("reqs") != OWED:
        return events
    ordered = events.copy()
    if mid == "M228":
        ordered["#3#"] = [events["#3#"], pages[4]]
    else:
        ordered["#15#"] = dict(desk, page=pages[:4])
    return ordered
