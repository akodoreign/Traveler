"""Meet Sanae again on the far side of the pond after Tadaka's toast."""
from copy import deepcopy

from crane_camp import access, CLEAR
from kudo_staging import code, flag, msg, page, setv, wait


STATE = "G1632"
DESC = {"type": 2, "defval": 0, "name": "Kakita: Tadaka raised his cup, return to Sanae"}
BEFORE = [flag("G347", False), flag(STATE, 0)]
AFTER = [flag("G347", False), flag(STATE, 1)]
WALK = "Join Lady Sanae by the lanterns west of the pond."
ENVOY = "The Lion envoy is expecting Kakita Rensei."
LADY = "Bring Kakita Rensei to speak to Lady Sanae."


def step(k, ms=0):
    return [code(f'::Rokugan.lanternBeat("{k}");')] + ([wait(ms)] if ms else [])


def stage(maps, variables):
    if "M211" not in maps:
        return
    if variables.setdefault(STATE, dict(DESC)) != DESC:
        raise ValueError("Review the invitation to the garden")
    e = maps["M211"]["event"]
    if "#85#" in e:
        meeting = e["#85#"]
        if (meeting.get("reqs0") != AFTER or meeting.get("mdlid") != "EP305"
                or step("cry")[0] not in meeting["page"][0]["cmdblock"]):
            raise ValueError("M211 #85 belongs to another event")
        return
    welcome = e["#7#"]["page"][1]
    before = welcome["cmdblock"][0]["cmdblocks"][0]
    tadaka = e["#10#"]
    toast = tadaka["page"][0]
    q = toast["cmdblock"]
    end, = (i for i,c in enumerate(before) if c.get("text","").startswith("A jealous painter"))
    if (before[0] != setv("G371") or end not in (6, 9)
            or q[12:14] != [setv("G348"), setv("G347")]
            or not q[0]["text"].startswith("A Lion envoy")
            or not q[5]["text"].startswith("Minutes later: a cry")
            or q[-1].get("dest", {}).get("mapid") != "M210"):
        raise ValueError("The garden dialogue or departure changed")
    welcome["reqs"] += [*deepcopy(BEFORE), flag("G1321")]
    before[:] = [
        *before[:2], *step("gaze", 1510), before[2],
        *step("border", 735), *before[3:end-2],
        *step("generals", 676), *before[end-2:end],
        *step("painter", 1060), before[end], *step("end"), *before[end+1:],
    ]
    # Both Charm interactions stay available until the toast. At the
    # pause, the pair move to the dark end and Sanae waits to the west.
    for key in ("#5#", "#6#", "#8#", "#9#", "#10#"):
        actor = e[key]
        if actor.get("reqs0") != [flag("G347", False)]:
            raise ValueError("Review the lantern dinner guests")
        actor["reqs0"] = deepcopy(BEFORE)
        for p in actor["page"]:
            need = list(p.get("reqs") or [])
            if key != "#6#":
                need.append(flag("G347", False))
            p["reqs"] = need + [flag(STATE, 0)]
    toast["cmdblock"] = [
        *access(ENVOY), CLEAR,
        *step("raise", 1175), q[0], q[1], *step("defend", 503), q[2],
        *step("fever", 655), q[3], *step("silence", 1090), q[4], *step("end"),
        CLEAR, setv(STATE, 1), msg(WALK),
    ]
    # Use the original M211 floor anchors in both raw and fitted maps.
    x,y,z,_ = tadaka["pos"]
    b = deepcopy(e["#6#"])
    b.update(name="*custom-85", pos=[x-27, y, z-8, 2], reqs0=deepcopy(AFTER))
    alarm = [
        *access(LADY), CLEAR, *step("cry", 1150), q[5], q[6],
        *step("cut", 1510), q[7], *step("steps", 1512), q[8],
        *step("witness", 765), *q[9:12], *step("end"),
        CLEAR, setv(STATE, 0), *q[12:],
    ]
    b["page"] = [page(alarm, deepcopy(AFTER), 2)]
    e["#85#"] = b



def original(events):
    """Rejoin the toast and its witness for the older garden checks."""
    e = deepcopy(events)
    if "#85#" not in e:
        return e
    witness = e.pop("#85#")["page"][0]["cmdblock"]
    toast = e["#10#"]["page"][0]
    intro = e["#7#"]["page"][1]

    def remove_shots(block):
        result = []
        for c in block:
            if c.get("code", "").startswith("::Rokugan.lanternBeat"):
                continue
            if c["cmd"] != "cmd_wait":
                result.append(c)
        return result

    assert witness[:3] == [*access(LADY), CLEAR]
    assert toast["cmdblock"][:3] == [*access(ENVOY), CLEAR]
    assert toast["cmdblock"][-3:] == [CLEAR, setv(STATE, 1), msg(WALK)]
    split = witness.index(setv(STATE, 0))
    assert witness[split-1] == CLEAR
    toast["cmdblock"] = (remove_shots(toast["cmdblock"][3:-3]) +
                         remove_shots(witness[3:split-1]) + witness[split+1:])
    p = intro["cmdblock"][0]["cmdblocks"]
    p[0] = remove_shots(p[0])
    del intro["reqs"][-3:]
    for n in (5, 6, 8, 9, 10):
        actor = e[f"#{n}#"]
        actor["reqs0"] = [flag("G347", False)]
        for row in actor["page"]:
            assert row["reqs"].pop() == flag(STATE, 0)
            if n != 6:
                assert row["reqs"].pop() == flag("G347", False)
            row["reqs"] = row["reqs"] or None
    return e
