"""Native gameplay-camera captures of route maps through the in-game test player (tools/playbot.py).

python -E capture.py TAG M390[:bx,bz] [M347 ...] [--all] [--sheet out.jpg]
  -> _art/preview/bot/<TAG>_<MID>/<TAG>_<MID>_a.png
Without bx,bz the player starts where the earlier sweep (sw_<MID>) started, else on open ground nearest the centre.
--all captures every map whose terrain is a route-style ground. --sheet writes a labelled contact sheet.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools"))
import playbot  # noqa: E402

OPEN = {"grass", "grass2", "dirt", "road", "sand", "snow", "mud", "cliff"}


def start(mid):
    log = REPO / "_art/preview/bot" / f"sw_{mid}" / "log.txt"
    m = re.search(r"BOT MAP %s ([\d.]+) ([\d.]+)" % mid, log.read_text(errors="replace")) if log.exists() else None
    if m:
        return float(m.group(1)), float(m.group(2))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scorpion-rework"))
    import voxel_to_parts as v2p
    w, _ = playbot.gm.make(mid)
    fam = np.vectorize(lambda b: v2p.tile_family(int(b)) in OPEN)(w.blk)
    mode = np.bincount(w.hgt[fam].astype(int).ravel()).argmax() if fam.any() else int(np.median(w.hgt))
    ok = fam & (w.hgt == mode)
    blocked = np.zeros_like(ok)
    for o in w.objs:
        if o["t"] == "fill":
            blocked[max(o["z"] - 1, 0):o["z"] + o["d"] + 1, max(o["x"] - 1, 0):o["x"] + o["w"] + 1] = True
    ok &= ~blocked
    zs, xs = np.nonzero(ok)
    if not len(zs):
        return w.w / 2, w.d / 2
    i = np.argmin((xs - w.w / 2) ** 2 + (zs - w.d / 2) ** 2 * 2)
    return float(xs[i]), float(zs[i])


def main():
    args = sys.argv[1:]
    tag = args[0]
    specs = [a for a in args[1:] if a.startswith("M")]
    if "--all" in args:
        idx = json.loads((REPO / "_tools/rpgcobo-tool/project/resource/native_environment/index.json").read_bytes())
        specs = sorted(m for m, r in idx.items() if isinstance(r, dict) and "_rs1_ground" in str(r.get("terrain")))
    shots = []
    for spec in specs:
        mid, _, at = spec.partition(":")
        bx, bz = (float(v) for v in at.split(",")) if at else start(mid)
        name = f"{tag}_{mid}"
        out = REPO / "_art/preview/bot" / name / f"{name}_a.png"
        if "--skip-done" in args and out.exists():
            shots.append((mid, out))
            continue
        playbot.launch(name, mid, bx, bz, ["wait 3500", f"shot {name}_a"], secs=90, quiet=True)
        print(mid, "ok" if out.exists() else "NO SHOT", flush=True)
        shots.append((mid, out))
    if "--sheet" in args:
        from PIL import Image, ImageDraw
        sheet_path = args[args.index("--sheet") + 1]
        W, H, cols = 480, 270, 4
        rows = (len(shots) + cols - 1) // cols
        sheet = Image.new("RGB", (W * cols, (H + 16) * rows), (16, 16, 16))
        d = ImageDraw.Draw(sheet)
        for k, (mid, p) in enumerate(shots):
            x, y = (k % cols) * W, (k // cols) * (H + 16)
            d.text((x + 4, y + 2), mid, fill=(255, 230, 0))
            if p.exists():
                sheet.paste(Image.open(p).convert("RGB").resize((W, H)), (x, y + 16))
        sheet.save(sheet_path, quality=82)


if __name__ == "__main__":
    main()
