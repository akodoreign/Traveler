"""Resume the directions after a rest in place, using the existing scene runner.

G1398 values 1–19 are serialized destinations and road menus. The IDs here
derive from the permanent objective registry, independently of map order.
"""
OFFSET = 1000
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
            oid = objective(block[i+2 if wrapped else i+1:])
            if oid is None:
                continue
            key = OFFSET + oid
            if key in seen:
                raise ValueError(f"Repeated save continuation {oid} in {mid} and {seen[key]}")
            seen[key] = mid
            if wrapped:
                if block[i-1] != marker(key):
                    raise ValueError(f"Check save continuation {oid} in {mid}")
            else:
                block[i:i+1] = [marker(key), cmd, marker(0)]
            return

    for mid, data in maps.items():
        for event in (data.get("event") or {}).values():
            for page in event.get("page") or []:
                visit(page.get("cmdblock") or [], mid)
    return seen
