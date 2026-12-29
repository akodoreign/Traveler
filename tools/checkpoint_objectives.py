"""Resume the directions after a rest in place, using the existing scene runner.

G1398 values 1–19 are serialized destinations and road menus. The IDs here
derive from objective or story location IDs, independently of map order.
"""
OFFSET = 1000
# These save points have no single objective ID. Keep one key per scene
# and let its own conditions choose the instructions again after load.
BRANCHES = {
    "M268": (2268, "G527", 1, (57, 58)),
    "M329": (2329, "G772", True, (98, 100)),
    "M330": (2330, "G772", True, (98, 100)),
    "M331": (2331, "G772", True, (98, 100)),
}
WAR_CAMP = 2337
PILGRIM = '::Rokugan.takeDisguise("A190", "A192");'


def marker(n):
    return {"cmd": "cmd_script", "code": f'::rpgvar["G1398"] = {n};', "desc": "SCRIPT"}


def objective(tail):
    """Only a short, unconditional instruction at the end of this scene."""
    if tail and tail[0].get("code") == PILGRIM:
        tail = tail[1:]
    if tail and tail[-1].get("cmd") == "cmd_screenfxoff":
        tail = tail[:-1]
    if not 2 <= len(tail) <= 3:
        return None
    end = tail[-1]
    if not (end.get("cmd") == "cmd_compute" and end.get("lvar") == "G1227"
            and end.get("desc") == "RT objective" and end.get("op") == "="
            and isinstance(end.get("rvar"), int) and end["rvar"] > 0):
        return None
    if all(c.get("cmd") == "cmd_showmsg" for c in tail[:-1]):
        return end["rvar"]
    return None


def continuation(mid, tail):
    oid = objective(tail)
    if oid is not None:
        if oid >= 1000:
            raise ValueError(f"Reserve a new continuation range for objective {oid}")
        return OFFSET + oid
    if tail and tail[-1].get("cmd") == "cmd_screenfxoff":
        tail = tail[:-1]
    # The three fronts can be played in any order. Their briefing has
    # no objective assignment, and the party has already been assembled.
    if (mid == "M337" and len(tail) == 1 and tail[0].get("cmd") == "cmd_showmsg"
            and tail[0].get("text", "").startswith("Three fronts, in any order")):
        return WAR_CAMP
    # Loading an old save at the third lectern must still resume key 1235.
    # The reader needs the copy and must still be waiting for rehearsal.
    if mid == "M233" and len(tail) == 1 and tail[0].get("cmd") == "cmd_if":
        guard = tail[0]
        reqs = [{"lvar": k, "op": "==", "rvar": False} for k in ("G426", "G434", "G1207")]
        reqs.insert(0, {"lvar": "G425", "op": "==", "rvar": True})
        branches = guard["cmdblocks"]
        if guard.get("reqs") == reqs and len(branches) == 1 and objective(branches[0]) == 235:
            return OFFSET + 235
    if mid not in BRANCHES or len(tail) != 1 or tail[0].get("cmd") != "cmd_if":
        return None
    key, flag, value, ids = BRANCHES[mid]
    test = tail[0]
    if test.get("reqs") != [{"lvar": flag, "op": "==", "rvar": value}]:
        return None
    if tuple(objective(b) for b in test["cmdblocks"]) != ids:
        raise ValueError(f"Review the alternate directions in {mid}")
    return key


def apply(maps):
    seen = {}

    def visit(block, mid):
        for i, cmd in enumerate(block):
            for child in cmd.get("cmdblocks") or []:
                visit(child, mid)
            if cmd.get("cmd") != "cmd_choices":
                continue
            choices = cmd["cmdblocks"]
            if len(choices) != 2 or choices[1] or not choices[0]:
                continue
            last = choices[0][-1]
            if last.get("cmd") != "cmd_showui" or last.get("key") != "menu_save":
                continue
            # Leave transfers and already wrapped choices alone. The same
            # map can be regenerated from a mix of fresh and installed pages.
            wrapped = i > 0 and block[i+1:i+2] == [marker(0)]
            key = continuation(mid, block[i+2 if wrapped else i+1:])
            if key is None:
                continue
            if key in seen:
                raise ValueError(f"Repeated save continuation {key} in {mid} and {seen[key]}")
            seen[key] = mid
            if wrapped:
                if block[i-1] != marker(key):
                    raise ValueError(f"Check save continuation {key} in {mid}")
            else:
                block[i:i+1] = [marker(key), cmd, marker(0)]
            return

    for mid, data in maps.items():
        for event in (data.get("event") or {}).values():
            for page in event.get("page") or []:
                visit(page.get("cmdblock") or [], mid)
    return seen
