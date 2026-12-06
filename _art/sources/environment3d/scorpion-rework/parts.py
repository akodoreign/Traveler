"""Clan palettes for the existing Comfy meshes (user 2026-12-06: generated 3D parts where voxels were, bright vibrant
colours; faded/washed-out is forbidden).

A generated building atlas has three families of colour: blue-grey roof tile, brown timber, pale plaster. Each family
is remapped to the clan's colour by luminance (the source's light and shade stay), so a whole town reads as one clan
instead of a generic saturation boost (which turns blue-grey roofs electric blue).
"""
import numpy as np

# family: (dark, mid, light) anchor colours; luminance 0..1 is mapped through them
CLANS = {
    "scorpion": {"roof": ((44, 6, 14), (176, 28, 42), (246, 104, 92)),
                 "wood": ((12, 8, 12), (52, 26, 32), (138, 70, 60)),
                 "plaster": ((150, 104, 74), (236, 206, 158), (255, 244, 214)),
                 "gold": (214, 160, 72)},
    "unicorn": {"roof": ((34, 12, 62), (112, 46, 172), (196, 150, 246)),
                "wood": ((48, 22, 10), (136, 74, 34), (226, 160, 90)),
                "plaster": ((168, 150, 126), (246, 238, 220), (255, 255, 248)),
                "gold": (230, 176, 60)},
    "dragon": {"roof": ((8, 40, 30), (24, 138, 92), (120, 226, 160)),
               "wood": ((40, 14, 10), (128, 40, 26), (214, 110, 60)),
               "plaster": ((170, 150, 110), (244, 232, 196), (255, 252, 232)),
               "gold": (236, 186, 70)},
    "autumn": {"roof": ((40, 14, 8), (170, 60, 24), (250, 150, 70)),
               "wood": ((36, 18, 10), (110, 56, 28), (200, 130, 70)),
               "plaster": ((170, 140, 100), (246, 226, 186), (255, 248, 226)),
               "gold": (240, 180, 60)},
    "volcanic": {"roof": ((8, 40, 30), (24, 138, 92), (120, 226, 160)),
                 "wood": ((40, 14, 10), (128, 40, 26), (214, 110, 60)),
                 "plaster": ((170, 150, 110), (244, 232, 196), (255, 252, 232)),
                 "gold": (236, 186, 70)},
    "kamen": {"roof": ((20, 10, 34), (96, 30, 120), (206, 86, 160)),
              "wood": ((40, 10, 10), (150, 34, 26), (236, 110, 56)),
              "plaster": ((170, 120, 70), (244, 208, 140), (255, 240, 200)),
              "gold": (240, 180, 60)},
}


def _hsv(rgb):
    r, g, b = (rgb[..., i] / 255. for i in range(3))
    mx, mn = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    d = mx - mn + 1e-9
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0)
    return h, s, mx


def _ramp(lum, anchors):
    lo, mid, hi = (np.asarray(a, float) for a in anchors)
    t = np.clip(lum, 0, 1)[..., None]
    return np.where(t < .5, lo + (mid - lo) * (t / .5), mid + (hi - mid) * ((t - .5) / .5))


def clan_recolor(clan, roof_bias=0.):
    pal = CLANS[clan]

    def f(rgb):
        rgb = np.asarray(rgb, float)
        h, s, v = _hsv(rgb)
        lum = (rgb @ [.299, .587, .114]) / 255.
        # stretch contrast a little so nothing sits in a washed-out middle grey
        lum = np.clip((lum - .5) * 1.18 + .52, 0, 1)
        from scipy.ndimage import gaussian_filter
        roof = (((h > 165) & (h < 265)) | ((s < .16) & (v < .55))).astype(float)
        plaster = ((s < .22) & (v >= .55)).astype(float) * (1 - roof)
        wood = 1 - roof - plaster
        # soft family weights: an atlas island never flickers between two families pixel by pixel
        ws = np.stack([gaussian_filter(m, 2.2) for m in (roof, plaster, wood)], -1)
        ws /= np.maximum(ws.sum(-1, keepdims=True), 1e-6)
        out = (ws[..., :1] * _ramp(lum + roof_bias, pal["roof"]) + ws[..., 1:2] * _ramp(lum, pal["plaster"]) +
               ws[..., 2:] * _ramp(lum, pal["wood"]))
        bright = gaussian_filter(((s > .45) & (v > .75)).astype(float), 1.2)[..., None] * (ws[..., 2:] > .5)
        out = out * (1 - .6 * bright) + np.asarray(pal["gold"], float) * .6 * bright   # fittings, signs: gold
        return out
    return f


def gradient(stops):
    ts = np.array([t for t, _ in stops])
    cols = np.array([c for _, c in stops], float)

    def f(rgb):
        lum = np.clip((np.asarray(rgb, float) @ [.299, .587, .114]) / 255. * 1.1, 0, 1)
        return np.stack([np.interp(lum, ts, cols[:, k]) for k in range(3)], -1)
    return f


# vivid natural ramps for rock and foliage
ROCK_SCORPION = [(0., (46, 12, 56)), (.22, (112, 28, 108)), (.45, (182, 44, 112)), (.68, (232, 98, 78)),
                 (.86, (255, 174, 92)), (1., (255, 234, 164))]
ROCK_WARM = [(0., (40, 18, 10)), (.3, (132, 62, 34)), (.6, (206, 128, 66)), (.85, (246, 196, 120)),
             (1., (255, 238, 190))]
CALCITE = [(0., (96, 34, 6)), (.4, (214, 120, 24)), (.75, (255, 196, 70)), (1., (255, 246, 190))]


def vivid_soft(rgb, sat=1.35, gain=1.06):
    """Lift a generated prop's own colours (never washed out), without changing what they are."""
    rgb = np.asarray(rgb, float)
    lum = rgb.mean(axis=-1, keepdims=True)
    return (lum + (rgb - lum) * sat) * gain
ROCK_COOL = [(0., (20, 26, 44)), (.3, (60, 78, 118)), (.6, (118, 146, 188)), (.85, (196, 214, 236)),
             (1., (250, 252, 255))]
