"""The Winter Court tournament at Shiro Akodo becomes the Ikoma Grand Sumai (user 2026-12-22): M511's three forced bokken
fights are three wrestling bouts (RokuganSumai.sk). The old fight stays as the fallback when a bout cannot start.
Patches the built map.json and weapon.json; gen_maps.py / gen_data.py carry the same change.

python -E tools/apply_sumai.py [--check]"""
import json
import os
import sys

DATA = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "_tools", "rpgcobo-tool", "project", "data"))
RES = "G1231"                                           # the last mini-game's result (gen_maps MINI_RES)
KIND = {58: "sumai_bard", 59: "sumai_matsu", 60: "sumai_wall"}
TEXT = {
    "The court's first contests: painting in the garden, then the bokken tournament.":
        "The court's first contests: painting in the garden, then the Grand Sumai.",
    "The Central Dojo. The hostess: \"The bokken tournament! Every samurai of the court may enter.\"":
        "The great hall, cleared to the walls, with a clay ring in the middle. The hostess: \"The Ikoma school's Grand Sumai! "
        "Every samurai of the court may enter. Please keep your sandals on.\"",
    "A Duel: first blood, no seconds. Losing a bout only ends your tournament.":
        "Wrestling: three bouts, no weapons. Losing a bout only ends your tournament.",
    "(He wants you to come to him. Every Crab does. Patience, or a feint.)":
        "(He wants you to come to him. Every Crab does. Break his holds until his foot moves.)",
}


def res(v):
    return [{"lvar": RES, "op": "==", "rvar": v}]


def walk(o):
    """Returns how many places changed."""
    n = 0
    if isinstance(o, list):
        for i, c in enumerate(o):
            if isinstance(c, dict) and c.get("cmd") == "cmd_battle1" and c.get("gid") in KIND and o[i - 1].get("desc") != "SUMAI":
                # [is Tamotsu here?, he steps out, the fight, he steps back, then the result]
                old, after = o[i - 2:i + 2], o[i + 2]
                assert old[0]["cmd"] == "cmd_script" and after["cmd"] == "cmd_if" and after["reqs"][0]["lvar"] == "RESULT"
                won = {"cmd": "cmd_if", "cmdblocks": [[{"cmd": "cmd_compute", "lvar": RES, "op": "=", "rvar": 1}]],
                       "reqs": [{"lvar": "RESULT", "op": "==", "rvar": 1}]}
                after["reqs"] = res(1)
                old[1:1] = []
                fight = old[:2] + [{"cmd": "cmd_script", "code": "", "desc": "SUMAI"}] + old[2:] + [won]
                o[i - 2:i + 2] = [
                    {"cmd": "cmd_compute", "lvar": RES, "op": "=", "rvar": 0},
                    {"cmd": "cmd_script", "code": '::rpgvar["%s"] = ::Rokugan.miniGame( "%s");' % (RES, KIND[c["gid"]]), "desc": "SCRIPT"},
                    {"cmd": "cmd_if", "cmdblocks": [fight], "reqs": res(0)}]
                return n + 1 + walk(o)
            n += walk(c)
    elif isinstance(o, dict):
        if o.get("cmd") == "cmd_showmsg" and o.get("text") in TEXT:
            o["text"] = TEXT[o["text"]]
            n += 1
        for v in o.values():
            n += walk(v)
    return n


def main():
    check = "--check" in sys.argv
    path = os.path.join(DATA, "map.json")
    raw = open(path, "rb").read()
    m = json.loads(raw)
    nl = b"\r\n" if b"\r\n" in raw else b"\n"
    dump = lambda o: json.dumps(o, indent=2, ensure_ascii=b"\\u" in raw).encode("utf-8").replace(b"\n", nl) + (b"\n" if raw.endswith(b"\n") else b"")
    assert dump(m) == raw, "map.json is not in the format this tool writes"
    n = walk(m["M511"]["event"]["#11#"])
    w = os.path.join(DATA, "weapon.json")
    t = open(w, "rb").read()
    t2 = t.replace(b"The bokken tournament's prize", b"The Grand Sumai's prize")
    print("M511: %d places changed; weapon.json %s" % (n, "changed" if t2 != t else "already right"))
    if check:
        sys.exit(1 if n or t2 != t else 0)
    if n:
        open(path, "wb").write(dump(m))
    if t2 != t:
        open(w, "wb").write(t2)


if __name__ == "__main__":
    main()
