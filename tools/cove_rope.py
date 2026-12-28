"""Cove Fort. Defeat Chihaya, walk to her mooring and examine the letters."""
from copy import deepcopy

from kudo_staging import code, either, event, flag, msg, page, setv, wait

PENDING = [flag("G390"), flag("G391", False)]
DUEL = [flag("G390", False), flag("G391", False)]
ROSTER = code('W = !!::rpgstat.members.find(@(p) p && p["dataid"] == "P101");')
LOCATE = ('    if( pid == "P101" && ::rpgvar["G390"] && !::rpgvar["G391"]'
          ' && ("M222" in road.dist)) return ["M222", 40.375, 7.18];')
HELD = code('W = (::rpgstat.countItems("I144",false)>0 || '
            '!!::rpgstat.storage.find(@(item) item && item.dataid=="I144"));')
REMIND = "Speak to Chihaya at the white ship's eastern mooring in Cove Fort."


def shot(name, ms):
    return [code('::Rokugan.coveRope("' + name + '");'), wait(ms)]


def stage(maps):
    e = maps["M222"]["event"]
    girl, reach = e["#2#"], e["#3#"]
    branch = reach["page"][0]["cmdblock"][0]
    if "#87#" in e:
        if (branch["reqs"] != DUEL or e["#87#"]["reqs0"] != PENDING
                or girl["reqs0"] != [flag("G391", False)]):
            raise ValueError("Cove Fort #87 is occupied")
        return
    s = branch["cmdblocks"][0]
    if (girl["mdlid"] != "EP497" or girl["reqs0"] != DUEL[:1]
            or branch["reqs"] != DUEL[:1] or s[0] != setv("G390")
            or s[6].get("gid") != 36 or s[11].get("itemid") != "I144"
            or s[13] != setv("G391")):
        raise ValueError("Inspect Chihaya and the signed letters")
    if s[14].get("reqs") != [flag("G392")]:
        # The original generation source predates the fitted cove, its
        # shipwright, storm seam and inland trip. Never silently award G392.
        raise ValueError("Install the Cove Fort repair route before the rope scene")

    girl["reqs0"] = [flag("G391", False)]
    girl["spawndist"] = 5
    girl["pos"] = [80.75, 4, 12.36, 0]
    branch["reqs"] = DUEL
    # Preserve both voiced introductions at the old command indices.
    leave = [code("::Rokugan.roadMotion.walk(::rpgstage,0,37.5,10.7,1270.);"),
             wait(1340), dict(cmd="cmd_ret")]
    ready = either(DUEL[:1], [
        ROSTER,
        either([flag("W", False)], [
            msg("The ronin on the rope is waiting for Captain Kakita."), dict(cmd="cmd_ret")]),
        *shot("balance", 2100)])
    # Restore the field before handing control to the normal battle.
    branch["cmdblocks"][0] = [
        ready, *s[1:6], *shot("ward", 1260), code('::Rokugan.coveRope("end");'), s[6],
        either([flag("RESULT", 1)], [], leave), s[0],
        *shot("sit", 1740), s[7], msg(REMIND),
        dict(setv("G1227", 244), desc="RT mooring")]

    # A prior G390-only save has already earned its chance to read the
    # letters. A copy in the bag or storage also counts as the reward.
    read = [ROSTER,
            either([flag("W", False)], [
                msg("Bring Captain Kakita to speak to Chihaya."), dict(cmd="cmd_ret")]),
            *shot("rest", 930), s[8], *shot("sash", 1960), s[9],
            *shot("read", 1990), s[10], HELD,
            either([flag("W", False)], s[11:13]),
            code('::Rokugan.coveRope("end");'), code("::rpgstage.searchpush = 0;"), *s[13:]]
    meet = event(87, [80.75, 4, 13.44, 0], [page(read, None, 1)])
    meet.update(reqs0=PENDING, spawndist=5)
    meet["mdl"]["r"] = [0, 1.0, 0, 1.36, 2.1, .92]
    e["#87#"] = meet

# The older raw Cove Fort layout predates M495, its gate and the fitted quay.
# Retain the installed repair and mooring events on either fresh parent build.
RAW = {1: ("EP488", [5, 4, 10, 2]), 2: ("EP497", [49, 4, 8, 0]),
       3: ("CE000", [49, 4, 11, 2])}
QUAY = {1: ("EP488", [31, 4, 14, 2]), 2: ("EP497", [75, 4, 12, 0]),
        3: ("CE000", [75, 4, 15, 2]), 81: ("CE000", [75, 4, 41, 0]),
        82: ("EP1141", [75, 4, 36, 0]), 83: ("EP413", [71, 4, 36, 0]),
        84: ("EP413", [79, 4, 36, 0]), 85: ("CE000", [75, 4, 37, 0]),
        86: ("EP413", [82, 4, 35, 0])}
RAID = [flag("G1761"), flag("G392", False),
        flag("G1762"), flag("NUM_I575", 1, ">="),
        flag("G1763"), flag("NUM_I576", 1, ">="),
        flag("G1764"), flag("NUM_I577", 1, ">="), flag("G1765", False)]


def identify(events, expected):
    for n, (model, pos) in expected.items():
        a = events.get(f"#{n}#", {})
        if (a.get("mdlid") != model or a.get("pos") != pos
                or a.get("name") != f"*custom-{n}"):
            raise ValueError(f"Inspect Cove Fort #{n} before retaining it")


def retain(mid, fresh, previous):
    if mid != "M222" or not previous:
        return
    old = previous["event"]
    if "#81#" not in old and "#87#" not in old:
        return
    expected = QUAY.copy()
    staged = "#87#" in old
    if staged:
        expected.update({2: ("EP497", [80.75, 4, 12.36, 0]),
                         87: ("CE000", [80.75, 4, 13.44, 0])})
    identify(old, expected)
    identify(fresh, RAW)
    for i in range(81, 88):
        if f"#{i}#" in fresh:
            raise ValueError(f"Cove Fort #{i} is occupied")
    ship = old["#1#"]["page"]
    trail = old["#81#"]["page"]
    if (len(ship) != 6 or len(trail) != 3 or flag("G1761", False) not in ship[1]["reqs"]
            or any(p["cmdblock"][0]["dest"]["mapid"] != "M495" for p in trail[1:])
            or any(old[f"#{n}#"]["reqs0"] != RAID for n in range(82, 87))):
        raise ValueError("Check the fitted repair and Chitosa's gate")
    for delivery in ship[3:5]:
        turn = delivery["cmdblock"]
        spent = [(c["itemid"], c["num"], c["op"]) for c in turn if c["cmd"] == "cmd_itemop"]
        if (spent != [("I575", 1, 1), ("I576", 1, 1), ("I577", 1, 1)]
                or setv("G392") not in turn or turn[-2].get("reqs") != [flag("G391")]):
            raise ValueError("Check the two repair outcomes")
    if (fresh["#2#"]["reqs0"] != DUEL[:1]
            or fresh["#3#"]["page"][0]["cmdblock"][0]["reqs"] != DUEL[:1]
            or "M221" not in str(fresh["#1#"]["page"])
            or old["#3#"]["page"][0]["cmdblock"][0]["reqs"] != (DUEL if staged else DUEL[:1])
            or (staged and old["#87#"]["reqs0"] != PENDING)):
        raise ValueError("Check the ship, mooring and trigger")
    # The lookout author owns its commands, including the lone visitor.
    # Keep the position of the fitted tower across both generated variants.
    identify(old, {5: ("CE000", [97, 4, 32, 2])})
    identify(fresh, {5: ("CE000", [71, 4, 28, 2])})
    for side in (old, fresh):
        if (side["#5#"]["page"][1]["reqs"] != [flag("G408")]
                or "I272" not in str(side["#5#"]["page"])):
            raise ValueError("Check the lookout platform")
    fresh["#5#"]["pos"] = list(old["#5#"]["pos"])
    for n in expected:
        key = f"#{n}#"
        fresh[key] = deepcopy(old[key])
