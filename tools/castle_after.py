"""Kyuden Hida after Crab chapter 4 (user 2026-12-24: yes to "should the gate open again after chapter 4"). The summer town M151 had
no way into the castle once the chapter was over (G286), so the castle's odd jobs and side stories were lost.
 - M151: the castle door works after the chapter (before it, the gate guard starts the siege night); the guard stands beside it.
 - M500: the way out leads to the winter town M141 before the chapter's end and to the summer town M151 after it.
 - the Winter Court's guests have gone home by then (the odd jobs, the guest helpers and the side stories stay).
Works on the built map.json; safe to run again.   python -E -X utf8 tools/castle_after.py"""
import copy
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project"))
END = "G286"
GONE = {"M501": ("#11#",), "M537": ("#8#",), "M538": ("#8#", "#9#", "#10#", "#11#"), "M539": ("#12#", "#13#"), "M541": ("#11#",)}


def req(v):
    return {"lvar": END, "op": "==", "rvar": v}


def gate(e, v):
    """The event, and each of its pages, only while the chapter's end is v."""
    e["reqs0"] = [r for r in e.get("reqs0") or [] if r["lvar"] != END] + [req(v)]
    for p in e.get("page") or []:
        p["reqs"] = [r for r in p.get("reqs") or [] if r["lvar"] != END] + [req(v)]


def new_key(ev):
    return "#%d#" % (max(int(k.strip("#")) for k in ev if k.strip("#").isdigit()) + 1)


def apply(mp):
    for m in ("M151", "M500"):                                              # an earlier run's doors come off first
        for k in [k for k, e in mp[m]["event"].items() if e.get("memo") == "castle-after"]:
            del mp[m]["event"][k]
    town, keep = mp["M151"]["event"], mp["M500"]["event"]
    door = copy.deepcopy(next(e for e in mp["M141"]["event"].values()
                              if e.get("role") == "portal" and e["dest"]["mapid"] == "M500"))
    k = new_key(town)
    door.update(memo="castle-after", name="*portal-" + k.strip("#"), reqs0=[req(True)])
    town[k] = door
    for e in town.values():                                                 # the guard of the days after: beside the door
        if e.get("role") == "villager" and e.get("msg", "").startswith("Quiet, after all that."):
            e["pos"][0] = door["pos"][0] - 6
    out = next(e for e in keep.values() if e.get("role") == "portal" and e["dest"]["mapid"] == "M141")
    out["reqs0"] = [req(False)]
    back = copy.deepcopy(out)
    k = new_key(keep)
    back.update(memo="castle-after", name="*portal-" + k.strip("#"), reqs0=[req(True)],
                dest={"mapid": "M151", "pos": [door["pos"][0] / 2.0, None, door["pos"][2] / 2.0 - 3.0, 2.0]})
    keep[k] = back
    n = 0
    for m, keys in GONE.items():
        for k in keys:
            gate(mp[m]["event"][k], False)
            n += 1
    print("castle after chapter 4: 2 doors, %d guests gone home" % n)
    return int(next(k for k, e in town.items() if e.get("memo") == "castle-after").strip("#"))


def swing(event):
    """The summer gate's leaves (native_environment/index.json, M151 portcullises) open for the new door too."""
    path = os.path.join(PROJ, "resource", "native_environment", "index.json")
    raw = open(path, "rb").read()
    text = raw.decode("utf-8")
    start = text.index('"portcullises"', text.index('\n  "M151": {'))
    row = text.index('"event": 12,', start)
    assert row - start < 200, "M151's gate row has moved"
    end = row + len('"event": 12,')
    text = text[:end] + re.sub(r'^(\s*)"also": \d+,', "", text[end:end + 60]) + text[end + 60:]
    pad = re.match(r"\s*", text[end:]).group(0)
    text = text[:end] + '%s"also": %d,' % (pad, event) + text[end:]
    json.loads(text)
    open(path, "wb").write(text.encode("utf-8"))


def main():
    path = os.path.join(PROJ, "data", "map.json")
    raw = open(path, "rb").read()
    mp = json.loads(raw)
    dump = lambda d: json.dumps(d, ensure_ascii=False, indent=2).encode("utf-8")
    nl = b"\r\n" if b"\r\n" in raw[:4000] else b"\n"
    tail = raw[len(raw.rstrip()):]
    assert dump(mp).replace(b"\n", nl) + tail == raw, "map.json is not in the format this tool writes"
    event = apply(mp)
    new = dump(mp).replace(b"\n", nl) + tail
    tmp = path + ".new"
    open(tmp, "wb").write(new)
    os.replace(tmp, path)
    swing(event)


if __name__ == "__main__":
    main()
