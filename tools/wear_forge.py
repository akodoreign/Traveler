"""Hats, headbands and half masks, made anew upon the head that wears them by tools/cpp/wear_forge.cpp.

    venv/Scripts/python -X utf8 -E tools/wear_forge.py [WORD ...]        -> E:/TravelerStage/remaster/out

Where a hat sits and how far it comes down is read from the old model (remaster/weapons_in), its colour too; the head itself
(the hair cut for a hat, where there is one) comes from the game. The pictures of the materials: tools/weapon_forge.py paint.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402
from weapon_forge import OUT, SOURCE, TEX, WORK, mixed, pm, rgb  # noqa: E402

HUMAN = "resource/native_human/"
HEADS = WORK / "weapons_in/heads"
# masks of cloth that a portrait was given, and the ones that are plain cloth by their name
CLOTH = {"side_bayushiguard_portrait_charcoal_cloth": ("side_bayushiguard_portrait_face", "26232a"),
         "side_naname_portrait_field_cloth": ("side_naname_portrait_face", "5a585c")}


# height of the tip of the nose and of the chin, read off pictures of the faces
FACES = {"side_shinobu": (105.7, 102.2), "side_rika": (107.1, 103.2), "side_sabu": (106.2, 101.5), "side_ichihito": (103.2, 100.5), "side_soshiofficer": (102.7, 100),
         "side_h_hunter": (105.7, 102), "side_nihime": (105.2, 101.2), "side_shoju": (104, 101.5), "side_morishu": (104.3, 99.6), "side_uyojimbo": (103.2, 100.5),
         "side_gatekeeper": (104.4, 99.9), "side_kenshai": (107.3, 102.2), "side_snakeelder": (104.7, 100), "side_yuko": (108.6, 102.9), "side_bayushiguard": (104.1, 100.1),
         "side_naname": (107.5, 102.6), "EP122_matched": (104.8, 101.9), "EP434_matched": (104.8, 101.9), "EP433_matched": (105, 101.6), "side_h_iuchi": (103.4, 100.5),
         "side_sergeant": (107.6, 103.7), "side_akuro": (105.7, 101.8), "side_beggarmonk": (106, 101.6), "side_oldpilgrim": (107.2, 101.4)}
LOCKS = {"side_shinobu": 47, "side_rika": 50, "side_yuko": 50}          # long hair beside the cheeks: the mask ends (in degrees) where it begins
BARE = {"side_osuko", "side_onaka", "side_shinobu", "side_bantaro"}         # (their portraits show no mask: RokuganNativeChara leaves it off)


# the helmets of foes: colours and crest of the man; rim, low: height of the brow and of the lowest lame
KABUTO = {
    "EP129_hunyuan_kabuto_cords_fit": dict(rim=111.6, low=104.3, chin=101.2, plate="2f5a4c", lame="24483f", trim="c4d4e4", lace="b8683c", cord="b8683c", leather="3f7a66", crest="wave", size=1.5, wings=1.5, plates=16),
    "EP137_hunyuan_kabuto_cords_fit": dict(rim=113.6, low=106.5, chin=101.6, plate="4a1c30", lame="3a1626", lace="c89a3a", cord="c89a3a", leather="7a2238", crest="sun", wings=1.5, finial="ball", plates=16, rivets=0),
    "EP143_hunyuan_kabuto_cords_fit": dict(rim=112.4, low=105.4, chin=101.2, plate="1c4a40", lame="163a33", lace="c89a3a", cord="c89a3a", leather="7a2238", crest="sun", wings=1.5, finial="ball", plates=16, rivets=0),
    "EP411_hunyuan_kabuto_cords_fit": dict(rim=112.6, low=105.4, chin=101.4, plate="5a2418", lame="46180f", lace="e0a83c", cord="c89a3a", leather="a06a1c", crest="horns", wings=1.5, finial="ball", plates=20, rivets=0),
    "EP414_hunyuan_kabuto_cords_fit": dict(rim=113.0, low=105.6, chin=101.6, plate="343c54", lame="2a3044", trim="c8ccd8", lace="b82a22", cord="b82a22", leather="8a2018", crest="crab", crestskin="lacquer", crestcolor="c8281c", ridges=0, wings=1.5, plates=14, rivets=6),
    "EP415_hunyuan_kabuto_cords_fit": dict(rim=114.6, low=106.8, chin=102, plate="3c4866", lame="303a54", trim="c8ccd8", lace="b82a22", cord="b82a22", leather="8a2018", crest="crab", crestskin="lacquer", crestcolor="c8281c", ridges=0, wings=1.5, plates=14, rivets=6),
    "EP419_hunyuan_kabuto_cords": dict(rim=113.8, low=105, chin=101.4, knot=117.4, plate="1a6a58", lame="145446", lace="e0b040", cord="e0b040", leather="1f7a8a", crest="mantis", size=1.3, wings=1.5, plates=18, rivets=4),
    "side_kisada_portrait_kabuto": dict(rim=112.2, low=104.0, chin=101.2, plate="26324e", lame="22304c", trim="5a78c4", metal="lacquer", lace="3a5aa0", cord="8a6a48", crest="diamonds", crestskin="gesso", crestcolor="e8ecf6", finial="spike", wings=0, ridges=0, rivets=0, plates=8, tall=1.12, peak=1.5, bow=0),
}


def lit(colour, least=.27):
    """A near-black dye, just light enough that its weave and folds can be seen."""
    r = rgb(colour)
    k = max(1, least / max(r))
    return "%02x%02x%02x" % tuple(round(255 * min(1, v * k)) for v in r)


def old(name):
    text = (SOURCE / (name + ".pm")).read_text(encoding="utf8", errors="replace")
    model = hf.Mesh((SOURCE / name).with_name(re.search(r'modeldata = "([^"]+)"', text)[1]).read_bytes())
    return np.array(model.stream[hf.POSITION], float)[:, :3], re.findall(r'name = "c([0-9a-f]{6})', text), model


def head(name):
    text = hf.read(HUMAN + name + ".pm").decode("utf8", "replace")
    file = HEADS / (name + ".mdl")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(hf.read(HUMAN + re.search(r'modeldata = "([^"]+)"', text)[1]))
    return file, np.array(hf.Mesh(file.read_bytes()).stream[hf.POSITION], float)[:, :3]


def kasa(name, face):
    p, colours, _ = old(name)
    up, o = np.array([0., 1, 0]), (p.min(0) + p.max(0)) / 2
    far = np.hypot(p[:, 0] - o[0], p[:, 2] - o[2])
    o[1] = np.median(p[far > far.max() * .95][:, 1])
    d = p - o
    h, r = d @ up, np.linalg.norm(d - np.outer(d @ up, up), axis=1)
    size = np.percentile(r, 99.5)
    # the hat must stay above the hair: the old outline and the head below it both hold the new one up
    _, q = head(face)
    q = q[q[:, 1] > o[1] - 1]
    e = q - o
    eh, er = e @ up, np.linalg.norm(e - np.outer(e @ up, up), axis=1)
    radius = [.6] + [size * k for k in (.12, .24, .36, .48, .60, .72, .84, .93, 1.0)]
    high = []
    for a in radius:
        near = h[abs(r - a) < size * .07]
        hair = eh[(er > a - size * .08) & (er < a + size * .04)]
        high.append(max(near.max() if len(near) else 0, (hair.max() + 1.0) if len(hair) and a < size * .7 else -9))
    high[-1] = 0
    high[-2] = min(high[-2], high[-3] * .45 + .1)
    # a real hat runs straight from crown to rim: the hull of these points from above
    keep = [0]
    for i in range(1, len(radius)):
        while len(keep) > 1 and (high[i] - high[keep[-2]]) * (radius[keep[-1]] - radius[keep[-2]]) >= (high[keep[-1]] - high[keep[-2]]) * (radius[i] - radius[keep[-2]]):
            keep.pop()
        keep.append(i)
    high = np.interp(radius, [radius[i] for i in keep], [high[i] for i in keep])
    high = high + np.array([.9, .5, .2] + [0] * 7)                  # (a peak, not a lamp shade)
    colour = max(colours, key=lambda c: sum(rgb(c)))
    red, green, blue = rgb(colour)
    straw = red > green > blue and red - blue > .15 and green > .3 * red + .1 and red - green < .3
    pale = max(red, green, blue) - min(red, green, blue) < .12 and red > .55
    ear = float(np.clip(np.percentile(abs(q[:, 2]), 97) + .2 if len(q) else 7, 5.5, size - 2))
    return "kasa", dict(ox=o[0], oy=o[1], oz=o[2], nx=up[0], ny=up[1], nz=up[2], radius=radius, height=high, ear=ear, weave="straw" if straw or pale else "ajiro",
                        color=lit(colour, .33), trim=mixed(colour, .45) if straw or pale else mixed(colour, .35), cord="8c2a22" if straw or pale else "b8892f")


def band(name, face):
    p, colours, model = old(name)
    on = model.weights()[:, model.bones.index("head")] > .5
    file, _ = head(face)
    ring = p[on]
    mid = (ring.min(0) + ring.max(0)) / 2
    way = np.arctan2(ring[:, 2] - mid[2], ring[:, 0] - mid[0]) % (2 * np.pi)
    level, deep = [], []
    for k in range(8):
        near = ring[abs((way - k * np.pi / 4 + np.pi) % (2 * np.pi) - np.pi) < .45]
        near = near if len(near) else ring
        level.append((np.percentile(near[:, 1], 4) + np.percentile(near[:, 1], 96)) / 2)
        deep.append(np.clip(np.ptp(near[:, 1]), 1.7, 2.7))
    level = list((np.array(level) + np.roll(level, 4)[[0, 7, 6, 5, 4, 3, 2, 1]] * 0 + np.array(level)[[0, 7, 6, 5, 4, 3, 2, 1]]) / 2)   # both sides alike
    return "band", dict(face=file, cx=mid[0], cz=0, level=level, deep=deep, color=lit(colours[0], .30), tail=11)


def half(face, colour, style):
    side = LOCKS.get(face.replace("_portrait_face", ""), 78)
    file, q = head(face)
    nose, chin = FACES[face.replace("_portrait_face", "").replace("_hatted", "")]
    near = q[(abs(q[:, 2]) < .8) & (abs(q[:, 1] - nose) < .5)]
    nx = float(near[:, 0].max())
    return "half", dict(face=file, nosex=nx, nosey=nose, chin=chin, side=side, color=lit(colour), style=style, tie=mixed(colour, .6) if style == "cloth" else "8c2a22")


def recipes():
    people = json.loads(hf.read(HUMAN + "index.json"))
    out = {}
    for key, p in people.items():
        hat, face = p.get("hat"), p.get("hatFace") or p.get("face")
        if hat and (SOURCE / (HUMAN + hat + ".pm")).exists() and "kabuto" not in hat and hat.startswith("EP"):
            points, _, model = old(HUMAN + hat)
            out[HUMAN + hat] = band(HUMAN + hat, face) if "tail" in model.bones else kasa(HUMAN + hat, face)
        mask = p.get("mask")
        if mask and re.fullmatch(r"EP\d+_mask_fit", mask):
            out[HUMAN + mask] = half(face, *look(old(HUMAN + mask)[1]))
        own = f"resource/native_chara/{key}_mask"
        if not p.get("portraitMask") and key not in BARE and face and (SOURCE / (own + ".pm")).exists():
            out[own] = half(p["face"], *look(old(own)[1]))
    for name, (face, colour) in CLOTH.items():
        out[HUMAN + name] = half(face, colour, "cloth")
    for name, spec in KABUTO.items():
        user = next(p for p in people.values() if p.get("hat") == name)
        face = user.get("hatFace") or user["face"]
        out[HUMAN + name] = "kabuto", dict(face=head(face)[0], **spec)
        if "knot" in spec:                                                          # a topknot is pressed flat beneath the bowl
            m = hf.Mesh(head(face)[0].read_bytes())
            m.stream[hf.POSITION][:, 1] = np.minimum(m.stream[hf.POSITION][:, 1], spec["knot"])
            (OUT / (HUMAN + face + ".mdl")).write_bytes(bytes(m.data))
    return out


def look(colours):
    """The middle one of the three tones is the mask's own; dark, dull masks are cloth, the others are lacquered."""
    colour = sorted(colours, key=lambda c: sum(rgb(c)))[len(colours) // 2]
    r = rgb(colour)
    return colour, "cloth" if max(r) < .38 or (max(r) - min(r) < .22 and max(r) < .72) else "lacquer"


def main(words):
    lines = []
    for name, (kind, spec) in recipes().items():
        if words and not any(w in name or w == kind for w in words):
            continue
        target = OUT / (name + ".mdl")
        target.parent.mkdir(parents=True, exist_ok=True)
        flat = lambda v: ",".join("%.3f" % x for x in v) if isinstance(v, (list, np.ndarray)) else "%.4f" % v if isinstance(v, float) else str(v)
        lines.append("\t".join([str(target), kind] + [f"{k}={flat(v)}" for k, v in spec.items()]))
        target.with_suffix(".pm").write_text(pm(target.name, [("woven_" + kind, TEX + "wear", 0, False)]), encoding="utf8", newline="\n")
    jobs = WORK / "wear_jobs.txt"
    jobs.write_text("\n".join(lines), encoding="utf8")
    r = subprocess.run([str(HERE / "cpp/bin/wear_forge.exe"), str(jobs)], capture_output=True, text=True)
    print("\n".join(ln.replace(str(OUT), "") for ln in r.stdout.splitlines() if "FAILED" in ln or len(lines) < 12))
    print(len(lines), "pieces", r.stderr.strip())
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
