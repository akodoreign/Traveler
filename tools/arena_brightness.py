"""How bright is every battle arena really? (user 2026-12-21: "battle arenas should never be that dark") One fight per
arena in the real engine, its own screenshot, and the brightness of the stage where the fighters stand (the UI strips
left out). Prints darkest first and appends to a CSV; a contact sheet goes to _art/preview/arena_brightness.png.
python -E tools/arena_brightness.py [ARENA ...] [--csv PATH] [--out NAME]"""
import collections
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine_lock  # noqa: E402
import subprocess  # noqa: E402

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool"))
PREVIEW = os.path.normpath(os.path.join(HERE, "..", "_art", "preview"))
TOO_DARK = 45                                            # median luma (0-255) of the stage


def arenas():
    """arena map id -> (map, gid) of one fight that uses it."""
    m = json.load(open(os.path.join(TOOL, "project", "data", "map.json"), encoding="utf-8"))
    out = {}
    for mid, x in sorted(m.items()):
        for g in (x.get("encount") or []) if isinstance(x, dict) else []:
            if g.get("enemies"):
                out.setdefault(g["mapid"], (mid, g["gid"]))
    return out, m


def shot(mid, gid, name, wait_ms=4500):
    rel = "tmp/rt_shot/%s_%d.raw" % (name, int(time.time()))
    raw = os.path.join(TOOL, rel)
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    os.makedirs(PREVIEW, exist_ok=True)
    with open(os.path.join(PREVIEW, "arena_%s.log" % name), "w") as lf:
        p = engine_lock.launch([os.path.join(TOOL, "rpgcobo.exe"), "-testplay", "-battle", mid, str(gid), "-debuglv",
                                "40", "-rtshot", rel, str(wait_ms)], cwd=TOOL, stdout=lf, stderr=subprocess.STDOUT)
        t0 = time.time()
        while time.time() - t0 < 45 and p.poll() is None and not (os.path.exists(raw) and os.path.getsize(raw) > 8):
            time.sleep(0.2)
        time.sleep(0.5)
        engine_lock.stop(p)
        p.wait(timeout=30)
    if not os.path.exists(raw):
        return None
    b = open(raw, "rb").read()
    w, h = int.from_bytes(b[0:4], "little"), int.from_bytes(b[4:8], "little")
    return Image.fromarray(np.frombuffer(b[8:8 + w * h * 4], np.uint8).reshape(h, w, 4)[..., :3].copy(), "RGB")


def measure(im):
    """(median, 90th percentile) luma of the stage: below the turn order, above the command panels."""
    a = np.asarray(im, float)
    h, w = a.shape[:2]
    y = (a[int(h * 0.24):int(h * 0.70), int(w * 0.02):int(w * 0.98)] * (0.2126, 0.7152, 0.0722)).sum(2)
    return float(np.median(y)), float(np.percentile(y, 90))


def main():
    a = sys.argv[1:]
    csv = a.pop(a.index("--csv") + 1) if "--csv" in a else ""
    name = a.pop(a.index("--out") + 1) if "--out" in a else "arena_brightness"
    want = [v for v in a if not v.startswith("--")]
    use, m = arenas()
    rows = []
    for am in want or sorted(use):
        mid, gid = use[am]
        im = shot(mid, gid, am)
        med, hi = measure(im) if im else (-1, -1)
        rows.append((med, hi, am, m[am].get("rsetid"), mid, gid, im))
        print("%s %-16s %s:%s  median %5.1f  p90 %5.1f  %s" % (am, rows[-1][3], mid, gid, med, hi,
              "NO SHOT" if not im else "TOO DARK" if med < TOO_DARK else ""), flush=True)
        if csv:
            new = not os.path.exists(csv)
            with open(csv, "a", encoding="utf-8") as f:
                f.write(("arena,preset,map,gid,median,p90,time\n" if new else "") + "%s,%s,%s,%s,%.1f,%.1f,%s\n" % (
                    am, rows[-1][3], mid, gid, med, hi, time.strftime("%Y-%m-%d %H:%M:%S")))
    rows.sort(key=lambda r: r[:3])
    print("darkest first:", [(r[2], r[3], round(r[0])) for r in rows][:30])
    sheet = Image.new("RGB", (1600, 225 * ((len(rows) + 3) // 4)))
    d = ImageDraw.Draw(sheet)
    for n, r in enumerate(rows):
        x, y = n % 4 * 400, n // 4 * 225
        if r[6]:
            sheet.paste(r[6].resize((400, 225)), (x, y))
        d.text((x + 6, y + 208), "%s %s  median %d" % (r[2], r[3], r[0]))
    sheet.save(os.path.join(PREVIEW, name + ".png"))


if __name__ == "__main__":
    main()
