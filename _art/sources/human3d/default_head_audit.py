"""List every human actor that still renders the legacy "default head".

A native field/cast actor takes its head from resource/native_human/index.json ("face"). Faces whose mesh has no
face atlas (only flat vertex-colour materials, at most a shared hair texture) are the old procedural heads from
before the Hunyuan portrait pass: in the gameplay camera they read as a plain, bald, featureless flesh ball.
This script resolves every sprite id that spawns a human (map events, the CV field presets, side-story looks,
battle foes, players, hirelings, Sadane strangers) to its native key and reports the ones on such a face.

    python _art/sources/human3d/default_head_audit.py [--all]     (--all also lists every event reference)
Exit status 1 when any default head remains.
"""
import json
import os
import re
import sys
import zlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
PROJECT = os.path.join(ROOT, "_tools", "rpgcobo-tool", "project")
PLUGIN = os.path.join(PROJECT, "plugin", "rokugan")


def load(rel):
    with open(os.path.join(PROJECT, rel), encoding="utf-8") as f:
        return json.load(f)


active = load("rtpacks/active.json")
ENTRIES, GENERATION = active["entries"], active["generation"]


def read(rel):
    """A project resource: the active pack wins over a loose file at the same path (rt_pack.sk)."""
    entry = ENTRIES.get(rel)
    if entry:
        with open(os.path.join(PROJECT, "rtpacks", GENERATION, entry[0]), "rb") as f:
            f.seek(entry[1])
            return zlib.decompress(f.read(entry[2]))
    path = os.path.join(PROJECT, rel)
    if os.path.exists(path):
        with open(path, "rb") as f:
            return f.read()
    return None


humans = load("resource/native_human/index.json")
roster = load("resource/native_chara/roster.json")
foes = load("resource/native_foe/index.json")
pics = load("resource/enemy_pic.json")

_face_cache = {}


def face_state(face):
    """'portrait' (has a face atlas), 'default' (flat legacy head) or 'missing'."""
    if face not in _face_cache:
        data = read("resource/native_human/%s.pm" % face)
        if data is None or read("resource/native_human/%s.mdl" % face) is None:
            _face_cache[face] = "missing"
        else:
            textures = re.findall(r'texture0 = "([^"]+)"', data.decode("utf-8", "replace"))
            atlas = [t for t in textures if "hair" not in t]
            _face_cache[face] = "portrait" if atlas else "default"
    return _face_cache[face]


def key_for_pic(mdlid):
    """An enemy_pic id -> the native roster key createNativeChara would use (or None)."""
    pic = pics.get(mdlid)
    path = pic and pic.get("pic3d")
    if not path:
        return None
    names = path.rsplit("/", 1)[-1][:-4].split("__")
    spec = roster.get(names[0])
    if not spec or (len(names) > 1 and names[1] != spec["weapon"] + "_own"):
        return None
    return names[0]


def look_tables():
    """fieldPresets (CV -> EP choices) and sideStoryLooks (EP -> EP) from RokuganLook.sk."""
    text = open(os.path.join(PLUGIN, "RokuganLook.sk"), encoding="utf-8").read()
    presets = {m.group(1): re.findall(r'"(EP\d+)"', m.group(2))
               for m in re.finditer(r'(CV\d+)\s*=\s*\[([^\]]*)\]', text)}
    story = dict(re.findall(r'(EP\d+)\s*=\s*"(EP\d+)"', text))
    return presets, story


def references():
    """(source, where, name, role, mdlid, native key, human index key) for every human spawn."""
    presets, story = look_tables()
    out = []
    maps = load("data/map.json")
    for mid in sorted(maps):
        for evid, ev in sorted((maps[mid].get("event") or {}).items()):
            mdlid = ev.get("mdlid")
            if not mdlid:
                continue
            name = ev.get("name") or ""
            msg = (ev.get("msg") or "")[:48]
            role = ev.get("role") or ""
            ids = [story[mdlid]] if mdlid in story else presets.get(mdlid, [mdlid])
            for pid in ids:
                key = key_for_pic(pid)
                if key:
                    out.append(("map", "%s %s" % (mid, evid), (name + " " + msg).strip(), role, mdlid, key, key))
                elif pid in foes and foes[pid].get("human") and pid in humans:
                    out.append(("map-foe", "%s %s" % (mid, evid), name, role, mdlid, pid, pid))
    for eid, en in sorted(load("data/enemy.json").items()):
        mdlid = en.get("mdlid")
        if mdlid in foes and foes[mdlid].get("human") and mdlid in humans:
            out.append(("foe", eid, en.get("name", ""), "battle", mdlid, mdlid, mdlid))
    for pid, pl in sorted(load("data/player.json").items()):
        key = key_for_pic(pl.get("mdlid") or "")
        if key:
            out.append(("player", pid, pl.get("name", ""), "party", pl["mdlid"], key, key))
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    try:
        import hirelings
        for h in hirelings.HIRELINGS:
            key = "side_" + h["key"]
            if key in roster:
                out.append(("hireling", "G293=%d" % h["n"], h["name"], "hireling", "", key, key))
    except Exception as ex:                                                # the hireling table is optional here
        print("(hirelings not read: %s)" % ex)
    return out


def main():
    show_all = "--all" in sys.argv
    defaults = {k: v["face"] for k, v in humans.items() if face_state(v["face"]) != "portrait"}
    refs = references()
    used = {}
    for r in refs:
        used.setdefault(r[6], []).append(r)
    print("native_human entries: %d; on a default (or missing) head: %d" % (len(humans), len(defaults)))
    for key in sorted(defaults):
        state = face_state(defaults[key])
        rs = used.get(key, [])
        print("\n%s  face=%s  [%s]  base=%s  references=%d" % (key, defaults[key], state, humans[key]["base"], len(rs)))
        for r in rs if show_all else rs[:12]:
            print("    %-8s %-14s %-6s %-8s %s" % (r[0], r[1], r[4], r[3], r[2][:70]))
        if not show_all and len(rs) > 12:
            print("    ... %d more (--all)" % (len(rs) - 12))
    unresolved = sorted({r[6] for r in refs if r[6] not in humans})
    if unresolved:
        print("\nreferenced keys without a native_human entry:", ", ".join(unresolved))
    return 1 if defaults else 0


if __name__ == "__main__":
    sys.exit(main())
