"""The Green Ronin's gate and the invitation to join his household."""
from copy import deepcopy
from kudo_staging import code, either, flag, msg, page, setv, wait

CUE = "::Rokugan.greenTeaBeat("
GUIDE = "Join Imuro and Sariko at the tea mat beside the house."
GATE = [flag("G341", False), flag("G312"), flag("G313", False)]
PARTIAL = [flag("G312"), flag("G341"), flag("G313", False),
           flag("G311", False), flag("G314", False)]


def beat(name, ms=0):
    first = code(f'{CUE}"{name}");')
    return [first, wait(ms)] if ms else [first]


def stage(maps):
    if "M205" not in maps:
        return
    events = maps["M205"]["event"]
    tea = events["#4#"]
    if "#131#" in events:
        old = events["#131#"]
        if old["name"] != "*custom-131" or old["page"][1]["reqs"] != PARTIAL:
            raise ValueError("The Green Ronin's gate needs its own event")
        if len(tea["page"]) != 2 or tea["page"][0]["trigger"] != 1:
            raise ValueError("Restore the whole invitation")
        return
    assert tea["pos"] in ([34,4,20,2],[8,4,16,2])
    gate = deepcopy(tea)
    op, = gate["page"][0]["cmdblock"]
    seq, = op["cmdblocks"]
    assert op["reqs"] == GATE[:2] and seq[0] == setv("G341")
    assert seq[1]["text"].startswith("Not a bandit camp")
    assert seq[6]["text"].startswith("It is now!") and seq[7]["text"].startswith("A tea mat.")
    assert seq[2]["reqs"] == [flag("G311")]
    accepted, challenge = seq[2]["cmdblocks"]
    level, fight, victory, drop = challenge
    assert fight["gid"] == 30 and fight["losefunc"] == 0 and victory == setv("G314")
    # The two original paths rejoin at the invitation. An old G314 remains a
    # valid victory even if the old walk-on latch itself is missing.
    accepted[:0] = beat("recognized", 841)
    challenge[:] = [either([flag("G314", False)], [
        *beat("spears", 947), level, *beat("end"), fight,
        either([flag("RESULT", 1)], [victory, *beat("lower", 1116), drop])])]
    back = dict(cmd="cmd_mapmove", dest=dict(mapid="M205", evid=1), remap=True, wipe=2)
    ask = [*beat("imuro", 1617), *seq[3:5], *beat("question", 567),
           seq[5], seq[6], *beat("invite", 1020), *beat("end"), msg(GUIDE)]
    op["reqs"] = deepcopy(GATE)
    op["cmdblocks"][0] = [
        *beat("gate", 1025), seq[1], seq[2], setv("G341", "G311"),
        either([flag("G311", False), flag("G314")], [seq[0]]),
        either([flag("G341")], ask, [back])]
    gate["name"] = "*custom-131"
    # Older builds set G341 before the fight. No ordinary save can interrupt
    # this runner. A lone latch in a restored map is neither outcome.
    gate["page"].append(page([either(deepcopy(PARTIAL), [setv("G341", False)])],
                              deepcopy(PARTIAL), trigger=6))
    events["#131#"] = gate
    idx, = [i for i,c in enumerate(seq) if c.get("name") == "Sariko"]
    start = idx + 1
    assert seq[start]["text"].startswith("A runner bursts in")
    assert [c["name"] for c in seq[start+1:start+3]] == ["Runner","Runner"]
    assert seq[start+4] == setv("G313")
    # Stay on #4 page 0, first conditional. Both direct Runner calls use
    # the event-specific green_ronin_runner recordings. Dialogue correction
    # inserts Imuro's two lines immediately before Sariko's question.
    meeting = [
        code("::rpgstage.searchpush = 0;"), *beat("tea", 1532), seq[7],
        *beat("boast", 784), *seq[8:11],
        *beat("friend", 815), *seq[11:14], *beat("understand", 928), *seq[14:17],
        *beat("wife", 821), *seq[17:start], *beat("runner", 1742), seq[start],
        *beat("news", 620), *seq[start+1:start+3], *beat("break", 1320), seq[start+3],
        *beat("end"), *seq[start+4:]]
    tea["pos"][0] += 13.5
    tea["pos"][2] += 2
    tea["mdl"]["r"] = [0,1.,0,.6,1.,.65]
    tea["spawndist"] = 1
    tea["page"] = [
        page([dict(cmd="cmd_if", reqs=[], cmdblocks=[meeting])],
             [flag("G341"), flag("G312"), flag("G313", False)], trigger=1),
        page([], deepcopy(PARTIAL), trigger=0)]


def original(room):
    before = deepcopy(room)
    e = before["event"]
    gate = e.pop("#131#")
    tea = e["#4#"]
    def clean(seq):
        return [c for c in seq if not c.get("code","").startswith(CUE) and c["cmd"] != "cmd_wait"]
    check, = tea["page"][0]["cmdblock"]
    arrival, = gate["page"][0]["cmdblock"]
    main, split, read, win, invite = clean(arrival["cmdblocks"][0])
    assert read == setv("G341","G311")
    spared, defended = split["cmdblocks"]
    raise_and_fight, = defended
    level, fight, result = clean(raise_and_fight["cmdblocks"][0])
    set_flag, drop = clean(result["cmdblocks"][0])
    split["cmdblocks"] = [clean(spared),[level,fight,set_flag,drop]]
    ask = clean(invite["cmdblocks"][0])
    assert ask.pop() == msg(GUIDE)
    meeting = check["cmdblocks"][0]
    assert meeting[0] == code("::rpgstage.searchpush = 0;")
    arrival["cmdblocks"][0] = [win["cmdblocks"][0][0], main, split, *ask, *clean(meeting[1:])]
    arrival["reqs"] = deepcopy(GATE[:2])
    gate["page"].pop()
    gate["name"] = "*custom-4"
    e["#4#"] = gate
    return before
