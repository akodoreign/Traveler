"""Arrivals close to the map's edge (user 2026-12-23: "i think the warp in point should be closer to the edge so you can get
out easier"). When every map got its strip of land past the old border, the ways out moved to the new edge but the arrival
points stayed 26 blocks (13 m) inside. This moves each arrival straight toward the way back out, to 3 m from it.

    python -E -X utf8 tools/arrive_near_edge.py [--write] [--skip FILE]     FILE: json list of "MAP #EV#" to leave alone
Prints and writes _art/preview/arrivals.json (the moved ones) for tools/test_arrivals.py."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from seamstresses import patch  # noqa: E402

DATA = os.path.join(HERE, "..", "_tools", "rpgcobo-tool", "project", "data")
OUT = os.path.join(HERE, "..", "_art", "preview", "arrivals.json")
NEAR = 5                                                                     # blocks from the way out (+ 1 m the engine adds)


def dests(e):
    out = [e["dest"]] if e.get("role") == "portal" and e.get("dest") else []

    def walk(c):
        if isinstance(c, dict):
            if "mapid" in c and ("pos" in c or "evid" in c):
                out.append(c)
            for v in c.values():
                walk(v)
        elif isinstance(c, list):
            for v in c:
                walk(v)
    walk(e.get("page"))
    return [d for d in out if d.get("mapid")]


def edge_strip(e):
    r = (e.get("mdl") or {}).get("r") or []
    return len(r) == 6 and r[3] >= 8


def moves(mp):
    want = {}
    for a, x in mp.items():
        for e in (x.get("event") or {}).values():
            for d in dests(e):
                if d.get("evid") is None or d["mapid"] not in mp:
                    continue
                b, key = d["mapid"], "#%s#" % str(d["evid"]).strip("#")
                mk = mp[b]["event"].get(key)
                if not mk or not str(mk.get("name", "")).startswith("*portal") or mk.get("role") == "portal":
                    continue                                                # (a real door keeps its place)
                for q in mp[b]["event"].values():
                    if not edge_strip(q) or not any(t["mapid"] == a for t in dests(q)) or q["pos"][3] != mk["pos"][3]:
                        continue
                    i = 0 if q["pos"][3] in (1, 3) else 2                    # the axis across the edge
                    far = abs(q["pos"][i] - mk["pos"][i])
                    if not 10 <= far <= 40:
                        continue
                    inside = 1 if q["pos"][i] < mp[b]["size"][i] / 2 else -1
                    want.setdefault((b, key), set()).add((i, q["pos"][i] + inside * NEAR))
    return {k: next(iter(v)) for k, v in want.items() if len(v) == 1}


def main():
    skip = set(json.load(open(sys.argv[sys.argv.index("--skip") + 1], encoding="utf-8"))) if "--skip" in sys.argv else set()
    done = []

    def change(mp):
        for (b, key), (i, v) in sorted(moves(mp).items()):
            if "%s %s" % (b, key) in skip:
                continue
            pos = mp[b]["event"][key]["pos"]
            done.append([b, key, list(pos), i, v])
            pos[i] = v
    path = os.path.join(DATA, "map.json")
    if "--write" in sys.argv:
        patch(path, change, indent=2)
    else:
        change(json.load(open(path, encoding="utf-8")))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(done, open(OUT, "w", encoding="utf-8"))
    print("arrivals: %d moved on %d maps%s" % (len(done), len({d[0] for d in done}), "" if "--write" in sys.argv else " (dry run)"))


if __name__ == "__main__":
    main()
