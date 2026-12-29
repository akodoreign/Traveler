"""The audience and the voices around the corner, before the four dawn choices."""
from copy import deepcopy

from kudo_staging import code, flag, setv, wait


def beat(k, duration=0):
    result = [code(f'::Rokugan.corridorBeat("{k}");')]
    if duration:
        result.append(wait(duration))
    return result


def stage(maps):
    for mid, key, guard, need in (("M206", "#7#", "G343", "G313"),
                                  ("M207", "#5#", "G344", "G343")):
        if mid not in maps:
            continue
        before = [flag(guard, False), flag(need)]
        p = maps[mid]["event"][key]["page"][1]
        branch, = p["cmdblock"]
        q = branch["cmdblocks"][0]
        opening = beat("kneel" if mid == "M206" else "corner")[0]
        if (p["trigger"] != 6 or branch["reqs"] != before or q[0] != setv(guard)):
            raise ValueError("Review the two stops at the Lion castle")
        visible = before + [flag("G1321"), flag("G316", False)]
        if opening in q:
            if p["reqs"] != visible:
                raise ValueError("The player must still be waiting for the guest room")
            continue
        if p["reqs"] != before:
            raise ValueError("The audience guards have changed")
        p["reqs"] = visible
        if mid == "M206":
            if (len(q) != 8 or q[2].get("text", "")[:9] != "The hall."
                    or q[4].get("name") != "Doji Sanae"
                    or q[7].get("dest", {}).get("mapid") != "M207"):
                raise ValueError("Review the original audience")
            q[:] = [q[0], q[1], *beat("kneel", 1410), q[2],
                    *beat("decree", 765), q[3], *beat("petition", 793), q[4],
                    *beat("refuse", 704), q[5], *beat("dismiss", 2140), q[6],
                    *beat("leave"), q[7]]
        else:
            if (len(q) != 11 or q[1].get("text", "")[:15] != "In the corridor"
                    or q[8] != setv("G316") or q[10]["rvar"] != 22):
                raise ValueError("Review the original corridor exchange")
            q[:] = [q[0], *beat("corner", 972), q[1], *beat("merchant", 648), q[2],
                    *beat("sergeant", 690), q[3], *beat("poems", 687), q[4],
                    *beat("pass", 3250), q[5], *beat("ignored", 792), q[6],
                    *beat("empty", 615), q[7], *beat("leave"), *q[8:]]


def before_meeting(maps):
    """Read back only the original two ordered scripts."""
    copy = deepcopy({k: maps[k] for k in ("M206", "M207")})
    for key, mid in (("#7#", "M206"), ("#5#", "M207")):
        p = copy[mid]["event"][key]["page"][1]
        q = p["cmdblock"][0]["cmdblocks"][0]
        if p["reqs"][-2:] == [flag("G1321"), flag("G316", False)]:
            del p["reqs"][-2:]
            q[:] = [row for row in q
                    if not row.get("code", "").startswith("::Rokugan.corridorBeat(")
                    and row["cmd"] != "cmd_wait"]
    return copy
