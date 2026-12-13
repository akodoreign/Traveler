"""Find washed-out (grey / pastel / desaturated) surfaces in the native environment index.

For every index row: terrain + placements -> .pm materials -> texture0 (loose first, then the active pack).
Effective colour of a material = alpha-weighted texture mean x basecol x area-weighted vertex colour (SMDL role 2).
Each material is weighted by its surface area in the map (triangle area x placement scale^2), so grounds, walls and
roofs dominate the ranking, as they dominate the screen.

python -E washout_audit.py [--maps M140 M141 ...] [--json out.json] [--top 60]
"""
from collections import defaultdict
import colorsys
import io
import json
from pathlib import Path
import re
import struct
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scorpion-rework"))
import env_io  # noqa: E402

ENV = env_io.ENV
DT = {**env_io.DT, 5: ("u1", 1), 2: ("i1", 1)}
PALE_OK = ("snow", "salt", "paper", "shoji", "washi", "ice", "frost", "cloud", "mist", "fog", "light", "glow",
           "flame", "fire", "water", "foam", "spray", "candle", "lantern_paper", "silk_white", "bone")


def smdl(b):
    n = b[9]
    pos = 14
    ch = {}
    for _ in range(n):
        role, kind, norm, width, stride, _z, offset, count = struct.unpack(">6BII", b[pos:pos + 14])
        pos += 14
        dt, size = DT[kind]
        ch[role] = np.frombuffer(b, dtype=dt, count=count * width, offset=pos).reshape(count, width)
        pos += count * width * size
    pos += 4
    ng = b[pos]
    pos += 1
    groups = []
    for _ in range(ng):
        _a, _b, _c, kind, rawlen, count = struct.unpack(">4BII", b[pos:pos + 12])
        pos += 12
        dt, _ = DT[kind]
        groups.append(np.frombuffer(b, dtype=dt, count=count, offset=pos).astype(np.int64))
        pos += rawlen + 4
    return ch, groups


MAT = re.compile(r'name = "([^"]+)".*?basecol = (0x[0-9a-fA-F]+).*?texture0 = (null|"[^"]*")', re.S)
_tex = {}
_asset = {}


def tex_mean(rel):
    if rel not in _tex:
        try:
            im = Image.open(io.BytesIO(env_io.read(ENV + rel, stage_first=False))).convert("RGBA")
            im.thumbnail((256, 256))
            a = np.asarray(im, dtype=np.float32)
            w = (a[..., 3] > 127).astype(np.float32)
            if w.sum() < 4:
                w = np.ones_like(w)
            rgb = a[..., :3]
            mean = (rgb * w[..., None]).sum((0, 1)) / w.sum()
            hsv = np.asarray(Image.fromarray(rgb.astype(np.uint8)).convert("HSV"), dtype=np.float32) / 255
            _tex[rel] = (mean, float((hsv[..., 1] * w).sum() / w.sum()))
        except FileNotFoundError:
            _tex[rel] = None
    return _tex[rel]


def asset(name):
    """-> list of (material name, texture rel, effective rgb, area m^2)."""
    if name not in _asset:
        out = []
        try:
            text = env_io.read(ENV + name + ".pm", stage_first=False).decode("utf-8", "replace")
            model = re.search(r'modeldata = "([^"]+)"', text).group(1)
            ch, groups = smdl(env_io.read(ENV + model, stage_first=False))
            pos = ch[0].astype(np.float64)
            vc = ch.get(2)
            for (mname, basecol, tex), ix in zip(MAT.findall(text), groups):
                tri = ix[: len(ix) // 3 * 3].reshape(-1, 3)
                if not len(tri):
                    continue
                p = pos[tri]
                area = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
                col = np.array([255., 255, 255])
                if tex != "null":
                    tm = tex_mean(tex.strip('"'))
                    if tm is None:
                        continue
                    col = tm[0].copy()
                bc = int(basecol, 16)
                col *= np.array([(bc >> 16) & 255, (bc >> 8) & 255, bc & 255]) / 255.   # ARGB
                if vc is not None:
                    v = vc[tri].reshape(-1, 3, vc.shape[1])[..., :3].astype(np.float64).mean(1)
                    col *= (v * area[:, None]).sum(0) / max(area.sum(), 1e-9) / 255.
                out.append((mname, tex.strip('"'), np.clip(col, 0, 255), float(area.sum())))
        except (FileNotFoundError, AttributeError, KeyError, struct.error, ValueError) as e:
            out = [("?", f"ERR {type(e).__name__}", np.zeros(3), 0.)]
        _asset[name] = out
    return _asset[name]


def classify(rgb):
    h, s, v = colorsys.rgb_to_hsv(*(rgb / 255.))
    if v < 0.16:
        return h, s, v, ""                      # dark: never "washed out"
    if s < 0.12:
        return h, s, v, "grey"
    if s < 0.26 and v > 0.45:
        return h, s, v, "pastel"
    if s < 0.22:
        return h, s, v, "dull"
    return h, s, v, ""


def audit(mids=None):
    idx = json.loads((env_io.PROJ / ENV / "index.json").read_bytes())
    report = {}
    for mid, row in sorted(idx.items()):
        if mids and mid not in mids or not isinstance(row, dict):
            continue
        uses = defaultdict(float)
        if row.get("terrain"):
            uses[row["terrain"]] += 1.
        for p in row.get("placements", []):
            uses[p[0]] += float(p[4]) ** 2 if len(p) > 4 else 1.
        mats = defaultdict(lambda: [0., np.zeros(3), set()])
        for name, k in uses.items():
            for mname, tex, rgb, area in asset(name):
                key = tex
                m = mats[key]
                m[0] += area * k
                m[1] += rgb * area * k
                m[2].add(name)
        total = sum(m[0] for m in mats.values()) or 1.
        rows = []
        for tex, (area, acc, users) in mats.items():
            if area <= 0:
                continue
            rgb = acc / area
            h, s, v, flag = classify(rgb)
            pale_ok = any(w in tex.lower() for w in PALE_OK)
            rows.append({"tex": tex, "share": area / total, "rgb": [int(round(c)) for c in rgb], "s": round(s, 3),
                         "v": round(v, 3), "flag": flag, "pale_ok": pale_ok, "assets": sorted(users)[:6]})
        rows.sort(key=lambda r: -r["share"])
        wash = sum(r["share"] for r in rows if r["flag"] and not r["pale_ok"])
        report[mid] = {"terrain": row.get("terrain"), "washed_share": round(wash, 3), "materials": rows}
    return report


def main():
    a = sys.argv[1:]
    mids = None
    if "--maps" in a:
        mids = set(x for x in a[a.index("--maps") + 1:] if x.startswith("M"))
    rep = audit(mids)
    if "--json" in a:
        Path(a[a.index("--json") + 1]).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    top = int(a[a.index("--top") + 1]) if "--top" in a else 60
    for mid, r in sorted(rep.items(), key=lambda kv: -kv[1]["washed_share"])[:top]:
        bad = [m for m in r["materials"] if m["flag"] and not m["pale_ok"]][:4]
        print(f"{mid} {r['washed_share']:.2f} {r['terrain']}")
        for m in bad:
            print(f"    {m['share']:.2f} {m['flag']:6s} rgb{tuple(m['rgb'])} s={m['s']:.2f} v={m['v']:.2f} {m['tex']}")


if __name__ == "__main__":
    main()
