"""Before / after screenshots of the foe variants (tools/foe_looks.py): each fight is shot twice in the real engine,
with the looks off (-rtnolook) and on, into _art/preview/foe_looks.png.
python -E tools/snap_foe_looks.py MAP:GID [MAP:GID ...] [--out NAME]"""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine_lock  # noqa: E402

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.normpath(os.path.join(HERE, "..", "_tools", "rpgcobo-tool"))
PREVIEW = os.path.normpath(os.path.join(HERE, "..", "_art", "preview"))


def shot(mid, gid, looks, wait_ms=7000):
    rel = "tmp/rt_shot/look_%s_%s_%d_%d.raw" % (mid, gid, looks, int(time.time()))
    raw, log = os.path.join(TOOL, rel), os.path.join(PREVIEW, "look_%s_%s_%d.log" % (mid, gid, looks))
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    os.makedirs(PREVIEW, exist_ok=True)
    args = [os.path.join(TOOL, "rpgcobo.exe"), "-testplay", "-battle", mid, gid, "-debuglv", "40", "-rtshot", rel,
            str(wait_ms)]
    with open(log, "w") as lf:
        p = engine_lock.launch(args + ([] if looks else ["-rt", "nolook"]), cwd=TOOL, stdout=lf,
                               stderr=subprocess.STDOUT)
        t0 = time.time()
        while time.time() - t0 < 60 and p.poll() is None and not (os.path.exists(raw) and os.path.getsize(raw) > 8):
            time.sleep(0.3)
        time.sleep(0.7)
        engine_lock.stop(p)
        p.wait(timeout=30)
    txt = open(log, errors="replace").read()
    print(mid, gid, "looks" if looks else "plain", [ln for ln in txt.splitlines() if "[RT] look" in ln or "shot" in ln])
    if not os.path.exists(raw):
        return None
    b = open(raw, "rb").read()
    w, h = int.from_bytes(b[0:4], "little"), int.from_bytes(b[4:8], "little")
    return Image.fromarray(np.frombuffer(b[8:8 + w * h * 4], np.uint8).reshape(h, w, 4)[..., :3].copy(), "RGB")


def main():
    a = sys.argv[1:]
    out = a.pop(a.index("--out") + 1) if "--out" in a else "foe_looks"
    fights = [v.split(":") for v in a if v != "--out"]
    sheet = Image.new("RGB", (1600, 450 * len(fights)))
    d = ImageDraw.Draw(sheet)
    for n, (mid, gid) in enumerate(fights):
        for looks in (0, 1):
            im = shot(mid, gid, looks)
            if im:
                sheet.paste(im.resize((800, 450)), (looks * 800, n * 450))
            d.text((looks * 800 + 10, n * 450 + 430), "%s group %s  %s" % (mid, gid, "AFTER" if looks else "BEFORE"))
    p = os.path.join(PREVIEW, out + ".png")
    sheet.save(p)
    print(p)


if __name__ == "__main__":
    main()
