"""The panels of the battle screen in lacquer and gold like the boards of the mini-games, at twice their size; every shape stays as it is.
    venv/Scripts/python -X utf8 -E tools/battle_panels.py       -> remaster/out/resource/efx/battleui/panel.png ..."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

RES = Path(__file__).resolve().parent.parent / "_tools/rpgcobo-tool/project/resource/efx/battleui"
IN = Path("E:/TravelerStage/remaster/panels_in")
OUT = Path("E:/TravelerStage/remaster/out/resource/efx/battleui")
NAMES = ("panel", "panel_party", "panel_wide", "msgbox", "msgbox_tall", "enemybox", "popover", "namepill")
S = 2


def waves(w, h, r=26):
    """Seigaiha: rows of overlapping fans."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    best = np.zeros((h, w), np.float32)
    done = np.zeros((h, w), bool)
    first = int(-1), int(h / (r / 2)) + 3
    for row in range(first[1], first[0], -1):                                 # the lowest fans lie in front
        cy = row * r / 2
        cx = np.round((x - (row % 2) * r) / (2 * r)) * 2 * r + (row % 2) * r
        d = np.hypot(x - cx, y - cy)
        inside = (d < r) & (y <= cy) & ~done
        ring = np.abs((d / r * 4 + .5) % 1 - .5) * r / 4
        best[inside] = np.clip(1.4 - ring, 0, 1)[inside]
        done |= inside
    return best


def panel(name):
    kept = IN / (name + ".png")
    if not kept.exists():
        IN.mkdir(parents=True, exist_ok=True)
        kept.write_bytes((RES / (name + ".png")).read_bytes())
    old = Image.open(kept).convert("RGBA")
    w, h = old.width * S, old.height * S
    a = np.asarray(old.getchannel("A").resize((w * 2, h * 2), Image.LANCZOS)).astype(np.float32) / 255
    top = a.max()
    mask = (a > top * .5).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    pad = cv2.copyMakeBorder(mask, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=0)
    d = cv2.distanceTransform(pad, cv2.DIST_L2, 5)[2:-2, 2:-2]                # how deep inside, in quarter units
    H, W = mask.shape
    v, u = np.mgrid[0:H, 0:W].astype(np.float32)
    v, u = v / H, u / W
    base = np.stack([14 + 22 * v + 10 * u, 22 - 6 * v, 44 + 6 * v + 4 * u], -1)      # midnight blue to plum
    gloss = np.clip(1 - v / .42, 0, 1) ** 1.3 * 26
    base += gloss[..., None] * np.array([.75, .9, 1.25])
    fan = waves(W, H, 52) * np.clip((u * .75 + v * .6 - .62) * 2.0, 0, 1)
    base += fan[..., None] * np.array([54, 44, 66]) * .55
    base *= (.72 + .28 * np.clip(d / 40, 0, 1))[..., None]
    gold = np.stack([np.interp(v + .12 * np.sin(u * 9), [0, .45, .55, 1.1], c) for c in ((255, 190, 150, 236), (228, 140, 100, 190), (156, 66, 42, 108))], -1)

    def line(mid, half):
        return np.clip(half + .8 - np.abs(d - mid), 0, 1)[..., None]
    rim = line(5.5, 2.6)
    inner = line(18, .9) * .55
    col = base * (1 - rim) + gold * rim
    col = col * (1 - inner) + gold * inner
    dark = np.clip(1 - np.abs(d - 1.2) / 2.0, 0, 1)[..., None]
    col = col * (1 - dark) + np.array([6, 5, 12]) * dark
    if min(w, h) > 120:                                                      # small lozenges in the middle of the long sides
        for cy in (18.0, H - 18.0):
            cx = W / 2
            g = np.abs(np.mgrid[0:H, 0:W][1] - cx) + np.abs(np.mgrid[0:H, 0:W][0] - cy)
            if mask[int(cy), int(cx)]:
                k = np.clip(13 - g, 0, 1)[..., None]
                col = col * (1 - k) + np.array([10, 8, 16]) * k
                k = np.clip(10 - g, 0, 1)[..., None]
                col = col * (1 - k) + np.array([255, 226, 150]) * k
    alpha = np.clip(d / 1.2, 0, 1) * (.93 if name != "popover" else .97)
    out = np.dstack([np.clip(col, 0, 255) * alpha[..., None], alpha * 255]).astype(np.float32)
    out = cv2.resize(out, (w, h), interpolation=cv2.INTER_AREA)
    out[..., :3] /= np.maximum(out[..., 3:] / 255, 1e-3)
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA").save(OUT / (name + ".png"))


if __name__ == "__main__":
    for n in NAMES:
        panel(n)
