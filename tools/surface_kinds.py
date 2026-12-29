"""Sorts the pictures on the world's surfaces: what tiles, what is an atlas of one object, what is a small card of flat colours.
Used by tools/surface_forge.py;  alone it prints the lists."""
from concurrent.futures import ProcessPoolExecutor
import io
import json
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image

import human_fit as hf

FOLDER = "resource/native_environment/"
CACHE = Path("E:/TravelerStage/remaster/surface_kinds.json")
KEEP = "water|river|sea|surf|flow|stream|brook|foam|glass|flame|fire|glow|lit$|light|mist|smoke|shadow|sky|storm|sign|mon$|crest|kanji|name|title|chart|scroll|board|banner|flag|pennon|standard|screen|leaf|leaves|foliage|blossom|petal|flower|fern|bracken|reed|vine|ivy|thorn|portrait|face|mask|painted|puff|lava|magma|floor_atlas|atlas|greenway|porchtail|shoji"
WORDS = (("tatami", "tatami|goza|rush_?mat|(?:^|_)mat$|straw|thatch|burlap"),
         ("cloth", "linen|cotton|canvas|cloth|silk|felt|carpet|rug|curtain(?!_oak|_brass)|noren|sail|indigo$|wool|hemp|rope|cord"),
         ("paper", "paper|washi|parchment"),
         ("gold", "gold|gilt|brass|bronze|copper"),
         ("iron", "iron|steel|metal|chain"),
         ("lacquer", "lacquer|vermil+ion|urushi|cinnabar"),
         ("roof", "roof|kawara|shingle|(?:^|_)tiles?(?:_|$)"),
         ("bark", "bark|trunk"),
         ("wood", "wood|oak|cedar|timber|plank|beam|bamboo|pillar|post|deck|cypress|pine|walnut|floor(?!_)|stave|hinoki|teak|door"),
         ("plaster", "plaster|cream|stucco|clay|whitewash|limewash|adobe|mortar"),
         ("moss", "moss|grass|meadow|lawn|turf|green$"),
         ("snow", "snow|frost|ice(?:_|$)"),
         ("sand", "sand(?!stone)|dune|beach|ash$|dust"),
         ("sett", "sett|cobble|paving|pave|ashlar|masonry|brick|flagstone|kaiu_stone|wall"),
         ("gravel", "gravel|pebble|shingle_beach|scree"),
         ("rock", "stone|rock|basalt|granite|slate|cliff|marble|jade|obsidian|boulder|sediment|limestone|cave|crystal|coral|ivory|bone"),
         ("earth", "earth|road|path|track|trail|mud|dirt|soil|field|bank|loam|ochre|ground|clay_floor|paddy|swamp|bed"))


def look(picture):
    """tile / atlas / card / still"""
    im = Image.open(io.BytesIO(picture))
    if im.mode in ("RGBA", "LA", "P") and np.asarray(im.convert("RGBA"))[..., 3].min() < 250:
        return "still"
    a = np.asarray(im.convert("RGB").resize((min(im.width, 512), min(im.height, 512)), Image.BILINEAR)).astype(float)
    flat = np.abs(np.diff(a, axis=1)).max(2) < 1.5
    if flat.mean() > .93:
        return "card"
    step = np.abs(np.diff(a, axis=1)).mean(), np.abs(np.diff(a, axis=0)).mean()
    seam = np.abs(a[:, 0] - a[:, -1]).mean(), np.abs(a[0] - a[-1]).mean()
    b = a[:a.shape[0] // 8 * 8, :a.shape[1] // 8 * 8].reshape(8, a.shape[0] // 8, 8, a.shape[1] // 8, 3).mean((1, 3))
    patchy = b.std((0, 1)).mean() / (a.mean() + 12)
    return "tile" if max(seam[0] / (step[0] + 2), seam[1] / (step[1] + 2)) < 4.5 and patchy < .16 else "atlas"


def name(block):
    return re.search(r'name = "([^"]*)"', block)[1]


def spread(files):
    """Metres of the world that one repeat of the picture covers (the middle of up to two places that use it)."""
    found = []
    for x, surface in files[:2]:
        text = hf.read(x).decode("utf8", "replace")
        blocks = re.findall(r"  \{\n(.*?)\n  \}", text, re.S)
        model = FOLDER + re.search(r'modeldata = "([^"]+)"', text)[1]
        if not hf.exists(model):                                            # (a few old material files have lost their model; nothing places them)
            continue
        m = hf.Mesh(hf.read(model))
        i = next(i for i, b in enumerate(blocks) if name(b) == surface)
        if 4 not in m.stream or i >= len(m.faces) or not len(m.faces[i]):
            continue
        p, uv, f = np.asarray(m.stream[0], float), np.asarray(m.stream[4]), np.asarray(m.faces[i])
        uv = uv.astype(float) / (65535 if uv.dtype.kind == "u" else 1)
        area = np.linalg.norm(np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), axis=1).sum()
        a, b = uv[f[:, 1]] - uv[f[:, 0]], uv[f[:, 2]] - uv[f[:, 0]]
        flat = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum()
        if flat > 0:
            found.append((area / flat) ** .5)
    return float(np.median(found)) if found else 0


def repeats(files):
    """How often the picture is laid side by side, at most (a painted atlas: about once)."""
    most = 0
    for x, surface in files[:3]:
        text = hf.read(x).decode("utf8", "replace")
        model = FOLDER + re.search(r'modeldata = "([^"]+)"', text)[1]
        if not hf.exists(model):
            continue
        m = hf.Mesh(hf.read(model))
        i = next(i for i, b in enumerate(re.findall(r"  \{\n(.*?)\n  \}", text, re.S)) if name(b) == surface)
        if 4 not in m.stream or i >= len(m.faces) or not len(m.faces[i]) or np.asarray(m.stream[4]).dtype.kind == "u":
            continue
        uv = np.asarray(m.stream[4]).astype(float)[np.unique(np.asarray(m.faces[i]))]
        most = max(most, float(np.min(np.percentile(uv, 98, axis=0) - np.percentile(uv, 2, axis=0))))
    return most


def judge(t, files):
    old = Path("E:/TravelerStage/remaster/surf_in") / (t.rsplit("/", 1)[-1].rsplit(".", 1)[0] + ".png")   # (as it was before the new ones)
    if not old.exists() and not hf.exists(FOLDER + t):
        return "gone", 0
    what = look(old.read_bytes() if old.exists() else hf.read(FOLDER + t))
    if what == "atlas" and repeats(files) > 1.6:                            # not seamless, but laid like wallpaper
        what = "laid"
    return what, spread(files) if what in ("tile", "laid") else 0


def kinds():
    if CACHE.exists():
        return json.loads(CACHE.read_text())
    used = {}
    for x in {x for x in hf.packs()[1] if x.startswith(FOLDER) and x.endswith(".pm")} | {FOLDER + p.name for p in (hf.PROJECT / FOLDER).glob("*.pm")}:
        if x:
            for b in re.findall(r"  \{\n(.*?)\n  \}", hf.read(x).decode("utf8", "replace"), re.S):
                v = dict(re.findall(r"^\s*(\w+) = (.+?),?\s*$", b, re.M))
                t = v.get("texture0", "null").strip('"')
                if t != "null":
                    u = used.setdefault(t, {"n": 0, "relief": 0, "lit": 0})
                    u["n"] += 1
                    u.setdefault("in", []).append((x, name(b)))
                    u["relief"] += not re.search(r"^null$|_sfn\.png|/sf_[a-z0-9]+_n\.png", v.get("texture1", "null"))
                    u["lit"] += v.get("tec", '"pbr.basic"').startswith('"pbr.basic') and "blend" not in v and "alphatest" not in v
    for t, u in used.items():
        low = t.rsplit("/", 1)[-1].rsplit(".", 1)[0].lower()
        low = re.sub(r"_(coastal_daylight|daylight|story|palette|v\d+|\d+|srgb)(?=_|$)", "", low)
        low = re.sub(r"_(daylight|palette)$", "", low)
        low = low.replace("m101_curtain_", "m101_").replace("silk_", "").replace("notice", "sign").replace("rice", "crop").replace("grounded", "")
        low = re.sub("(clay|copper|gilt)_(path|silt)", "path", low)
        u["kind"] = next((k for k, w in WORDS if re.search(w, low)), "") if not re.search(KEEP, low) else "still"
    with ProcessPoolExecutor(6) as pool:
        for t, seen in zip(used, pool.map(judge, used, [u.pop("in") for u in used.values()], chunksize=12)):
            used[t]["look"], used[t]["m"] = seen
    for t, u in used.items():                                               # pictures of a running series: moving water, fire
        stem = re.match(r"(.*?)(\d\d)(_[a-z_]+)?\.\w+$", t)
        if stem and hf.exists(FOLDER + f"{stem[1]}{(int(stem[2]) + 1) % 100:02d}{stem[3] or ''}.png") and hf.exists(FOLDER + f"{stem[1]}{(int(stem[2]) + 5) % 100:02d}{stem[3] or ''}.png"):
            u["look"] = "still"
    CACHE.write_text(json.dumps(used))
    return used


if __name__ == "__main__":
    from collections import Counter
    k = kinds()
    print(Counter((v["look"], v["kind"] or "?", bool(v["relief"])) for v in k.values() if v["lit"]).most_common(80))
    for want in sys.argv[1:]:
        print(want, " ".join(t[4:-4] for t, v in sorted(k.items()) if v["look"] + ":" + (v["kind"] or "?") == want and not v["relief"])[:3500])
