"""The read-through before the voice recording (user 2026-12-22: "read the text and listen to it, see if it make sense or
needs exposition as you go. and add it"): explanations added, slips and lines that don't speak well put right.

_script_edits.json: [{map, ev, op: replace|before|after|choice, name, old, new, new_name}]. Run after a rebuild of map.json, last
of the text passes (after apply_dialog_fixes). Safe to run again: an edit already in place is skipped.

python -E tools/apply_script_edits.py [--check]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = os.path.join(HERE, "_script_edits.json")
MAP = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "data", "map.json"))


def lists(o):
    """Every list of commands under o, innermost last."""
    if isinstance(o, list):
        if any(isinstance(c, dict) and "cmd" in c for c in o):
            yield o
        for c in o:
            yield from lists(c)
    elif isinstance(o, dict):
        for c in o.values():
            yield from lists(c)


def box(c, name, text):
    return isinstance(c, dict) and c.get("cmd") == "cmd_showmsg" and (c.get("name") or "") == name and c.get("text") == text


def apply(m, edits):
    """Returns (changed, already there, not found)."""
    done = there = 0
    lost = []
    for x in sorted(edits, key=lambda x: x["op"] == "replace"):              # (additions first: they look for the old text)
        page = m.get(x["map"], {}).get("event", {}).get(x["ev"], {}).get("page") or []
        n = k = 0
        new_name = x["name"] if x["op"] == "replace" else x.get("new_name", "")
        for cmds in list(lists(page)):
            i = 0
            while i < len(cmds):
                if x["op"] == "choice":                                       # (a menu entry: old -> new)
                    for key in ("text0", "text1", "text2", "text3") if cmds[i].get("cmd") == "cmd_choices" else ():
                        n += cmds[i].get(key) == x["old"]
                        k += cmds[i].get(key) == x["new"]
                        if cmds[i].get(key) == x["old"]:
                            cmds[i][key] = x["new"]
                elif x["op"] == "replace":
                    if box(cmds[i], x["name"], x["old"]):
                        cmds[i]["text"] = x["new"]
                        n += 1
                    elif box(cmds[i], x["name"], x["new"]):
                        k += 1
                elif box(cmds[i], new_name, x["new"]):
                    k += 1
                elif box(cmds[i], x["name"], x["old"]):
                    j = i - 1 if x["op"] == "before" else i + 1
                    if not (0 <= j < len(cmds) and box(cmds[j], new_name, x["new"])):
                        add = {"cmd": "cmd_showmsg", "key": "message_talk", "name": new_name, "text": x["new"],
                               "uiclose": cmds[i].get("uiclose", 2)}
                        cmds.insert(i if x["op"] == "before" else i + 1, add)
                        n += 1
                        i += 1
                i += 1
        done += n
        there += k
        if not n and not k:
            lost.append(x)
    return done, there, lost


def main():
    raw = open(MAP, "rb").read()
    m = json.loads(raw)

    def dump(o):
        b = json.dumps(o, indent=2, ensure_ascii=b"\\u" in raw).encode("utf-8")
        if b"\r\n" in raw:
            b = b.replace(b"\n", b"\r\n")
        return b + (b"\n" if raw.endswith(b"\n") else b"")

    assert dump(m) == raw, "map.json is not in the format this tool writes"
    done, there, lost = apply(m, json.load(open(TABLE, encoding="utf-8")))
    print("%d boxes changed, %d already right, %d edits without their box" % (done, there, len(lost)))
    for x in lost:
        print("   ", x["map"], x["ev"], x["op"], x["old"][:70])
    if "--check" in sys.argv:
        sys.exit(1 if done or lost else 0)
    if done:
        open(MAP, "wb").write(dump(m))


if __name__ == "__main__":
    main()
