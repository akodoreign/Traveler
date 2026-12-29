"""Bring Tadanobu's confession from the east pier to Lady Sanae's quarters."""
from copy import deepcopy

from crane_camp import access, CLEAR
from kudo_staging import code, either, flag, msg, page, setv, wait


HERE = [flag("G402", False), flag("G403", False), flag("G401")]
HEARING = HERE + [flag("G415", False)]
DELIVER = HERE + [flag("G415")]
RECALL = [flag("G1649"), flag("G385"), flag("G401", False)]
ROOM = "Take Tadanobu's letters to Lady Sanae in her quarters by the west pier."
SHORE = "The magistrate is on the east pier."
BRING = "Bring Kakita Rensei to speak to Lady Sanae."


def step(name, ms=0):
    cmd = code(f'::Rokugan.pierBeat("{name}");')
    return [cmd, wait(ms)] if ms else [cmd]


def recall(pages):
    # The raw port is built before the dialogue edits. Put the existing
    # invitation in its usual slot so it cannot overtake the new return.
    if len(pages) == 1:
        from apply_dialog_fixes import FIXES, msg as line
        fix, = (f for f in FIXES if f[:2] == ("page", "M220/#3#"))
        p = deepcopy(pages[0])
        p["cmdblock"] = [deepcopy(x) if isinstance(x, dict) else line(*x) for x in fix[3]]
        pages.append(p)
    if len(pages) != 2 or pages[1]["cmdblock"][1]["lvar"] != "G1649":
        raise ValueError("Review Sanae's invitation back onto the ship")
    pages[0]["reqs"] = [flag("G385"), flag("G401", False)]
    pages[1]["reqs"] = deepcopy(RECALL)
    for p in pages:
        if p["cmdblock"][-1] != CLEAR:
            p["cmdblock"].append(deepcopy(CLEAR))


def stage(maps):
    if "M220" not in maps:
        return
    port = maps["M220"]["event"]
    desk, lady, pier = (port[f"#{i}#"] for i in (2, 3, 29))
    send = pier["page"][1]
    # A completed hunt cannot open the earlier commission again, even
    # when an imported history lacks the original ship assignment.
    invite=desk["page"][1]["reqs"]
    if flag("G401",False) not in invite:
        if invite!=[flag("G362"),flag("G385",False)]:
            raise ValueError("Check the port servant's original invitation")
        invite.append(flag("G401", False))
    if len(lady["page"]) == 3:
        if (desk["page"][-1]["reqs"] != HERE or lady["page"][2]["reqs"] != DELIVER
                or lady["page"][1]["reqs"] != RECALL or send["reqs"] != HEARING + [flag("G1321")]):
            raise ValueError("Check the two port meetings")
        return
    if (lady["reqs0"] != [flag("G385"), flag("G402", False)]
            or len(desk["page"]) != 3 or send["trigger"] != 6):
        raise ValueError("Check the pier and Sanae's quarters")
    opening = send["cmdblock"][0]["cmdblocks"][0]
    cut, = (i for i, c in enumerate(opening) if c.get("text", "").startswith("Doji Sanae's quarters. She reads"))
    if (cut not in (4, 6) or opening[0] != setv("G415") or opening[cut-1]["text"] != "Indeed, magistrate."):
        raise ValueError("Check Shinken's arrival")
    rest = opening[cut:]
    got, missed = rest[7]["cmdblocks"]
    if (rest[7]["reqs"] != [flag("G398")] or got[1]["itemid"] != "I145"
            or rest[8]["reqs"] != [flag("G397")] or rest[9] != setv("G402")):
        raise ValueError("Review Tadanobu's letters and the screen")
    # G401 + G415 is itself evidence that the commission has ended on
    # an older save. Do not grant a ship, hire a guest or replay the hunt.
    lady["reqs0"] = [flag("G402", False)]
    recall(lady["page"])
    where = either([flag("G415")], [msg(ROOM)], [msg(SHORE)])
    desk["page"].append(page([*access(BRING), where, CLEAR], deepcopy(HERE), 2))
    send["reqs"] = deepcopy(HEARING) + [flag("G1321")]
    opening[:] = [
        opening[0], *step("fleet", 1380), *opening[1:cut-2],
        *step("credit", 855), opening[cut-2], *step("reply", 748), opening[cut-1],
        *step("home", 1780), *step("release"), msg(ROOM), CLEAR,
    ]
    got[:0] = step("screen", 1495)
    missed[:0] = step("empty", 651)
    brothers = rest[8]["cmdblocks"][0]
    brothers[1:1] = step("brothers", 1005)
    office = [
        *access(BRING), CLEAR, setv("G1649", False), *step("letters", 1010), *step("study", 870), rest[0],
        *step("edge", 475), rest[1], *step("confess", 699), rest[2], rest[3],
        *step("surprise", 418), rest[4], *step("smile", 595), rest[5], rest[6],
        *rest[7:9], *step("release"), CLEAR, *rest[9:],
    ]
    lady["page"].append(page(office, deepcopy(DELIVER), 2))
