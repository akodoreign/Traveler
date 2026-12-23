"""Seat the shared hats on every head that has no hat of its own size.

The shared hat models (native_tailoring A102 A103 A110 A113 A143 A160 A170 A171 A172, and the plain cones, cloths and
kabuto of the foes) were made for one old, tall head, so on the portrait heads they floated. This measures each head
(eye line, crown, width) and writes for it, in native_tailoring/index.json:

    "hatFits": {face model: {"face": face with the hair pressed under a hat, item or kind: [sx, sy, sz, tx, ty, tz]}}

RokuganNativeChara.sk scales and moves the hat by that on the head bone. Eye lines are read off pictures (EYES).

    python tools/human_fit_hats.py [--check]        # --check only prints the measured fits
"""
import json
import sys
from pathlib import Path

import numpy as np

import human_fit as h
import human_fit_repair as repair

WIDE = ("A102", "A103", "A113", "A170", "A171", "cone")
HELMET = ("A110", "A160")
BAND = ("A143", "A172", "linen")
# Masks one looks through: height of the middle of their eyeholes. The other masks (A146, A148, A174) only cover the mouth.
HOLES = {"A114": 104, "A145": 104.2, "A147": 103.4, "A149": 104, "A150": 104.2, "A151": 105.4}
# Height of the pupils of each head (model units).
EYES = {
    "trav_rensei_modelled": 107.25, "trav_gendo_modelled": 107.7, "side_yosai_modelled": 107.6, "side_yosai": 107.2,       # these three have hats of their own size
    "EP122_matched": 106.5, "EP433_matched": 107.2, "EP434_matched": 106.5, "side_beggarmonk": 107.7,
    "EP1304_matched": 107, "EP432_matched": 107, "side_akodorin": 106, "side_akuro": 109, "side_ashimita": 107,
    "side_bayushiguard": 106.5, "side_craneguard": 106, "side_drunksailor": 107.5, "side_ferryman": 108.3,
    "side_ff_boatman": 105, "side_gaijintrader": 106.3, "side_gonta": 109, "side_goro": 109.3, "side_gusai": 106.7,
    "side_h_archer": 106.3, "side_h_ferryarcher": 105.2, "side_h_fisherman": 105.6, "side_h_iuchi": 105.6,
    "side_h_shrinearcher": 106.8, "side_h_sparrow": 105.5, "side_h_veteran": 108, "side_h_yari": 107.3,
    "side_haku": 107.3, "side_hanae": 107, "side_hayato": 106.3, "side_hidden1": 107, "side_hiruto": 107.5,
    "side_kafu_nosword": 105.5, "side_kage_ch3": 108, "side_kasiko": 106.3, "side_lionrider": 105.4,
    "side_lionsergeant": 106, "side_mcaptain": 106.4, "side_michio": 105.6, "side_mobleader": 108,
    "side_oldpilgrim": 108.5, "side_pilgrimagent": 107.5, "side_rui": 108, "side_ryoichi": 108, "side_ryuko": 106.5,
    "side_sabu": 106, "side_sachiko": 107.5, "side_sanro": 104.4, "side_seppunguard": 106.8, "side_sergeant": 108.5,
    "side_soshiofficer": 104.6, "side_takanobu": 107.2, "side_ushimo": 106, "side_yosuke": 106, "trav_haruki_modelled": 107.2,
    "trav_mitsue_modelled": 107.1, "trav_natsuko_modelled": 107.7, "trav_sayo_modelled": 107.25, "trav_shizue_modelled": 107.4,
    "trav_tamotsu_modelled": 108.62,
    "trav_haruki": 105.3, "trav_mitsue": 107, "trav_natsuko": 108, "trav_sayo": 106.5, "trav_shizue": 108, "trav_tamotsu": 110,
}


def measure(face):
    points = h.mesh("native_human/" + face)[0].points
    name = face.replace("_portrait_face", "")
    eye = EYES[name]
    level = [points[abs(points[:, 1] - y) < .8] for y in np.arange(eye + 2, eye + 7)]
    side = np.array([(np.quantile(p[:, 2], .02), np.quantile(p[:, 2], .98)) for p in level])
    deep = np.array([(np.quantile(p[:, 0], .03), np.quantile(p[:, 0], .98)) for p in level])
    crown = eye + 5
    for y in np.arange(eye + 5, points[:, 1].max(), .5):
        row = points[abs(points[:, 1] - y) < .5]
        if len(row) < 8 or np.ptp(np.quantile(row[:, 2], (.03, .97))) < 9.5:
            break
        crown = y + 1
    z0, z1 = np.median(side, 0)
    x0, x1 = np.median(deep, 0)
    if x1 - x0 > 2.6 * (z1 - z0) / 2 + 4:       # a ponytail behind the head is not head
        x0 = x1 - 2.6 * (z1 - z0) / 2 - 4
    return {"eye": eye, "crown": min(crown, eye + 14), "wide": (z1 - z0) / 2, "deep": (x1 - x0) / 2,
            "x": (x0 + x1) / 2, "z": (z0 + z1) / 2, "front": x1}


def fits(m):
    """Scale and shift for each kind of hat. The pattern is the hand-made set of trav_gendo (eye 106.3, half width 6.5)."""
    out = {}
    grow = m["wide"] / 6.5
    for kind in WIDE:
        low, high = {"cone": (115, 125), "A171": (120, 143)}.get(kind, (121, 135.5))
        base = {"A170": .8, "cone": .9}.get(kind, .87)
        s = base * np.clip(.4 + .6 * grow, 1, 1.5)
        need = m["crown"] + 1.6 - (m["eye"] + .4)
        tall = max(need / (high - low), 1.) if kind != "A171" else 1.
        brim = m["eye"] + (1.9 if kind == "cone" else .4)       # the plain cone's rim is flat, the others rise in front
        out[kind] = (s, min(tall, 1.45), s, m["x"], brim - low * min(tall, 1.45), m["z"])
    for kind, top in zip(HELMET, (126.8, 129.5)):
        s = .82 * np.clip(.2 + .8 * grow, 1, 1.75)
        tall = max((m["crown"] + 1.2 - m["eye"]) / (top - 108), .62)
        out[kind] = (max(s, .82 * m["deep"] / 9), tall, s, m["x"] + (1.05 if kind == "A110" else -.7),
                     m["eye"] - 108 * tall, m["z"] - .9 * s / .82)
    for kind in ("A143", "A172"):               # the closed ring made for trav_gendo
        sx, sz = (m["deep"] + .35) / 8.45, (m["wide"] + .35) / 6.5
        out[kind] = (sx, 1., sz, m["x"] - .85 * sx, m["eye"] - 106.3, m["z"] - .1 * sz)
    sx, sz = (m["deep"] + .5) / RING[0], (m["wide"] + .5) / RING[1]
    out["linen"] = (sx, .8, sz, m["x"] - RING[2] * sx, m["eye"] + 4.6 - RING[3] * .8, m["z"])
    return {k: [round(float(v), 3) for v in fit] for k, fit in out.items()}


def linen_ring():
    model, _ = h.mesh("native_human/EP401_hat")
    ring = model.points[model.weights()[:, model.bones.index("head")] > .9]
    ring = ring[ring[:, 1] > ring[:, 1].max() - 5]
    return (np.ptp(ring[:, 0]) / 2, np.ptp(ring[:, 2]) / 2, (ring[:, 0].max() + ring[:, 0].min()) / 2, ring[:, 1].mean())


RING = linen_ring()


def mask_fit(face):
    """The mouth masks sit well on trav_rensei (eye 108.3, nose tip 10.2 forward): carry them to this face's eyes and nose."""
    points = h.mesh("native_human/" + face)[0].points
    eye = EYES[face.replace("_portrait_face", "")]
    nose = points[(abs(points[:, 2]) < 1.5) & (points[:, 1] > eye - 5) & (points[:, 1] < eye - 1.5), 0].max()
    return [1.0, 1.0, 1.0, round(float(np.clip(nose - 10.2, -3, 3)), 3), round(eye - 108.3, 3), 0.0]


def eye_mask_fit(face, item):
    """Eyeholes on the eyes, and the mask just far enough forward that the face stays behind it."""
    lift = EYES[face.replace("_portrait_face", "")] - HOLES[item]
    skin = h.mesh("native_human/" + face)[0].points
    mask = h.mesh("native_tailoring/" + h.table("native_tailoring/index.json")["items"][item]["mesh"])[0].points + (0, lift, 0)
    gaps, nose = [], []
    for y in np.arange(lift + HOLES[item] - 4.5, lift + HOLES[item] + 2, .7):
        for z in np.arange(-4.2, 4.3, .7):
            here = [p[(abs(p[:, 1] - y) < .5) & (abs(p[:, 2] - z) < .5), 0] for p in (skin, mask)]
            if len(here[0]) and len(here[1]):
                gaps.append(here[0].max() - here[1].max())
                if abs(z) < 1.2 and y < lift + HOLES[item]:
                    nose.append(gaps[-1])
    forward = max(np.quantile(gaps, .95) + .3, max(nose) + .4)
    return [1.0, 1.0, 1.0, round(float(np.clip(forward, -4, 4)), 3), round(lift, 3), 0.0]


def model_of(kind):
    if kind == "cone":
        return "native_human/EP501_hat"
    record = h.table("native_tailoring/index.json")["items"][kind]
    return "native_tailoring/" + record["mesh"]


def under(face, m, fit):
    """The face mesh with everything that would stick through a hat drawn in towards the middle of the head."""
    middle = np.array((m["x"], m["eye"] + 1.5, m["z"]))
    turns, rises = 48, 24
    room = np.full((turns, rises), np.inf)
    ceiling = np.inf
    for kind in fit:
        if kind in BAND:
            continue
        shell = np.zeros((turns, rises))
        model, _ = h.mesh(model_of(kind))
        s = np.array(fit[kind])
        ceiling = min(ceiling, model.points[:, 1].max() * s[1] + s[4] - middle[1] - .9)
        tri = (model.points * s[:3] + s[3:])[np.vstack(model.faces).astype(int)] - middle
        for u, v in ((1 / 3, 1 / 3), (.1, .1), (.8, .1), (.1, .8), (.45, .45), (.45, .1), (.1, .45)):
            p = tri[:, 0] * (1 - u - v) + tri[:, 1] * u + tri[:, 2] * v
            far = np.linalg.norm(p, axis=1)
            rise = np.arcsin(np.clip(p[:, 1] / np.maximum(far, 1e-6), -1, 1)) / (np.pi / 2)
            k = (rise > .02) & (far > 3)
            a = ((np.arctan2(p[k, 2], p[k, 0]) / (2 * np.pi)) * turns).astype(int) % turns
            np.maximum.at(shell, (a, np.minimum((rise[k] * rises).astype(int), rises - 1)), far[k])
        room = np.minimum(room, np.where(shell > 0, shell, np.inf))
    wide = room.copy()                              # the tightest of the neighbouring directions
    for da in (-1, 0, 1):
        for dr in (-1, 0, 1):
            shifted = np.roll(room, da, 0)
            shifted = np.roll(shifted, dr, 1) if dr == 0 else np.concatenate(
                (shifted[:, :1], shifted[:, :-1]) if dr > 0 else (shifted[:, 1:], shifted[:, -1:]), 1)
            wide = np.minimum(wide, shifted)
    model, _ = h.mesh("native_human/" + face)
    p = model.points - middle
    far = np.linalg.norm(p, axis=1)
    rise = np.arcsin(np.clip(p[:, 1] / np.maximum(far, 1e-6), -1, 1)) / (np.pi / 2)
    a = ((np.arctan2(p[:, 2], p[:, 0]) / (2 * np.pi)) * turns).astype(int) % turns
    limit = wide[a, np.clip((rise * rises).astype(int), 0, rises - 1)] - .7
    limit = np.minimum(limit, ceiling / np.maximum(p[:, 1] / np.maximum(far, 1e-6), 1e-3))    # a cone is open on top
    s = np.minimum(1, limit / np.maximum(far, 1e-6))
    ease = np.clip((rise + .45) / .45, 0, 1)        # hair below the rim fades back to where it was
    ease = ease * ease * (3 - 2 * ease)
    s = 1 - (1 - s) * ease
    data = h.Mesh(bytes(model.data))
    data.stream[h.POSITION][:] = p * s[:, None] + middle
    return data


def surface(points, faces):
    """Points spread over the triangles, dense enough to feel for the outline of a head."""
    tri = points[np.vstack(faces).astype(int)]
    out = [points]
    for u, v in ((1 / 3, 1 / 3), (.5, 0), (0, .5), (.5, .5)):
        out.append(tri[:, 0] * (1 - u - v) + tri[:, 1] * u + tri[:, 2] * v)
    return np.vstack(out)


def wrap(face, m, kind, fit, source):
    """A cloth band laid round this head: every point of the ring keeps its thickness and follows the hair's outline."""
    model, _ = h.mesh(source)
    data = h.Mesh(bytes(model.data))
    s = np.array(fit)
    p = model.points * s[:3] + s[3:]
    ring = np.ones(len(p), bool) if kind != "linen" else model.points[:, 1] > model.points[:, 1].max() - 6
    low, high = p[ring, 1].min(), p[ring, 1].max()
    skull, _ = h.mesh("native_human/" + face)
    q = surface(skull.points, skull.faces)
    q = q[(q[:, 1] > low + .4) & (q[:, 1] < high - .4)] - (m["x"], 0, m["z"])
    bins = 72
    limit = (m["deep"], m["wide"])
    turn = np.arange(bins) * 2 * np.pi / bins
    oval = 1 / np.hypot(np.cos(turn) / limit[0], np.sin(turn) / limit[1])
    a = np.round(np.arctan2(q[:, 2], q[:, 0]) / (2 * np.pi) * bins).astype(int) % bins
    far = np.hypot(q[:, 0], q[:, 2])
    use = far < 1.4 * oval[a]
    edge = oval * .75
    for i in range(bins):                       # a cloth lies on the bulk of the hair, not on its stray ends
        near = far[use & (np.minimum((a - i) % bins, (i - a) % bins) < 2)]
        near = near[near > .7 * oval[i]]
        if len(near) > 5:
            edge[i] = max(edge[i], np.quantile(near, .85))
    for _ in range(4):
        edge = (np.roll(edge, 1) + 2 * edge + np.roll(edge, -1)) / 4
    c = p - (m["x"], 0, m["z"])
    angle = (np.arctan2(c[:, 2], c[:, 0]) / (2 * np.pi) * bins) % bins
    i = np.floor(angle).astype(int) % bins
    f = angle - np.floor(angle)
    grow = (edge[i] * (1 - f) + edge[(i + 1) % bins] * f) + .3
    # thickness: how far each point stands off the inner side of the ring, measured in the ring itself
    own = np.hypot(c[:, 0], c[:, 2])
    inner = np.full(bins, np.inf)
    np.minimum.at(inner, np.round(angle[ring]).astype(int) % bins, own[ring])
    inner = np.where(np.isfinite(inner), inner, np.nan)
    inner = np.interp(np.arange(bins), np.flatnonzero(~np.isnan(inner)), inner[~np.isnan(inner)], period=bins)
    base = inner[i] * (1 - f) + inner[(i + 1) % bins] * f
    new = grow + (own - base)
    c[:, [0, 2]] *= (new / np.maximum(own, 1e-6))[:, None]
    data.stream[h.POSITION][:] = c + (m["x"], 0, m["z"])
    return data


def cover(face, source):
    """A foe's mouth cloth laid on this face: every point stands just off the skin in its own direction."""
    skull, _ = h.mesh("native_human/" + face)
    model, _ = h.mesh(source)
    data = h.Mesh(bytes(model.data))
    m = measure(face)
    p = model.points * (1, 1, .86) + (0, m["eye"] - 107.6, m["z"])
    middle = np.array((m["x"] - 1, 0, m["z"]))
    q, c = surface(skull.points, skull.faces) - middle, p - middle
    spin, turn = np.arctan2(q[:, 2], q[:, 0]), np.arctan2(c[:, 2], c[:, 0])
    far, own = np.hypot(q[:, 0], q[:, 2]), np.hypot(c[:, 0], c[:, 2])
    new = own.copy()
    for i in range(len(c)):
        near = (abs(q[:, 1] - c[i, 1]) < 1.1) & (abs(spin - turn[i]) < .17) & (far < 14)
        if near.any():
            new[i] = far[near].max() + .35
    # the cloth is a few layers thick: keep the order they lie in
    layer = own - np.array([own[(abs(c[:, 1] - c[i, 1]) < 1) & (abs(turn - turn[i]) < .12)].min() for i in range(len(c))])
    c[:, [0, 2]] *= ((new + np.minimum(layer, .5)) / np.maximum(own, 1e-6))[:, None]
    # these cloths were built inside out (the game only drew their outline), so both sides are drawn now
    streams = {k: np.concatenate((v, v)) for k, v in data.stream.items()}
    streams[h.POSITION] = np.concatenate((c, c)) + middle
    streams[h.NORMAL] = np.concatenate((v := data.stream[h.NORMAL].astype(int), -v)).clip(-32767, 32767)
    faces = [np.concatenate((f.astype(int), f.astype(int)[:, ::-1] + len(c))) for f in model.faces]
    return h.Mesh(repair.write(model, streams, faces))


def write_model(folder, text, name, data):
    head, tail = text.split(b'modeldata = "', 1)
    folder = h.PROJECT / "resource" / folder
    (folder / f"{name}.pm").write_bytes(head + f'modeldata = "{name}.mdl"'.encode() + tail.split(b'"', 1)[1])
    (folder / f"{name}.mdl").write_bytes(bytes(data.data))
    return name


def own_hats():
    """{(character, slot): (model, kind)}: the hats, cloths and masks that belong to one character and were not fitted."""
    out = {}
    for key, record in h.table("native_human/index.json").items():
        for slot in ("hat", "headband", "mask"):
            name = (record.get(slot) or "").removesuffix("_fit")
            if not name or not h.exists(f"resource/native_human/{name}.pm"):
                continue
            if slot == "headband" and any(a.get("replacesHeadband") for a in record.get("portraitAccessories", [])):
                continue
            model, _ = h.mesh("native_human/" + name)
            if slot == "mask":
                kind = "mask" if len(model.points) == 216 else None
            elif name.endswith("kabuto_cords") and key != "EP419":
                kind = "A160" if model.points[:, 1].max() > 129 else "A110"
            else:
                kind = {576: "cone", 182: "linen"}.get(len(model.points))
            if kind:
                out[key, slot] = name, kind
    return out


def playable():
    """{character: face} of everyone who can be handed a hat."""
    humans = h.table("native_human/index.json")
    pictures, players = h.table("enemy_pic.json"), json.loads((h.PROJECT / "data/player.json").read_text("utf8"))
    picture = [(pictures.get(p.get("mdlid")) or {}).get("pic3d") for p in players.values() if isinstance(p, dict)]
    keys = {Path(p).stem.split("__")[0] for p in picture if p}
    return {key: humans[key]["face"] for key in sorted(keys) if key in humans}


def dye_bands():
    """The cloth of the head bands in each clan's colour, from trav_gendo's green one and the old A143 dye sheets."""
    from PIL import Image
    import io
    index = "native_tailoring/tex/"
    old, _ = h.mesh("native_tailoring/A143")
    uv = old.stream[h.UV].astype(float)[:, :2]
    uv = (uv / 65535 if old.stream[h.UV].dtype.kind == "u" else uv) % 1
    cloth = Image.open(io.BytesIO(h.read(f"resource/{index}trav_gendo_A143_material4k_srgb.png"))).convert("RGB")
    cloth = np.asarray(cloth.resize((512, 512), Image.LANCZOS), float)
    grain = cloth.mean(2) / cloth.mean()
    for clan in h.table("native_gear/gear.json")["clans"]:
        sheet = np.asarray(Image.open(io.BytesIO(h.read(f"resource/{index}{clan}/A143.png"))).convert("RGB"), float)
        color = np.median(sheet[(uv[:, 1] * (len(sheet) - 1)).astype(int), (uv[:, 0] * (len(sheet) - 1)).astype(int)], 0)
        color *= 118 / color.max()
        path = h.PROJECT / "resource" / index / clan
        path.mkdir(parents=True, exist_ok=True)
        Image.fromarray(np.clip(grain[:, :, None] * color, 0, 255).astype(np.uint8)).save(
            path / "hachimaki.png", optimize=True)


def put(text, key, value, pack):
    """Replace one top-level value of a json file (or add it at the end) and leave every other byte alone."""
    index = json.loads(text)
    if key in index:
        old = f'"{key}":' + pack(index[key])
        assert text.count(old) == 1
        text = text.replace(old, f'"{key}":' + pack(value))
    else:
        end = text.rstrip()
        text = end[:-1] + f',"{key}":' + pack(value) + "}" + text[len(end):]
    assert json.loads(text)[key] == value
    return text


def main():
    humans, tailor = h.table("native_human/index.json"), h.table("native_tailoring/index.json")
    items = {}                                      # face: the shared hats it can be seen in
    for key, face in playable().items():
        items.setdefault(face, set()).update(
            i for i in WIDE + HELMET + BAND if i[0] == "A" and not h.tailored("headFits", f"{key}:{i}"))
    for key, record in humans.items():
        if record.get("hatItem") and f"{key}:{record['hatItem']}" not in tailor["headFits"]:
            items.setdefault(record["face"], set()).add(record["hatItem"])
    items = {face: worn for face, worn in sorted(items.items()) if worn}
    own = {who: hat for who, hat in own_hats().items() if not humans[who[0]].get("hatItem")}
    shapes = {face: set(worn) for face, worn in items.items()}
    for (key, slot), (name, kind) in own.items():
        if kind != "mask":
            shapes.setdefault(humans[key]["face"], set()).add(kind)
    fit, hatted = {}, {}
    for face, worn in sorted(shapes.items()):
        m = measure(face)
        fit[face] = fits(m)
        print(face, {k: round(float(v), 1) for k, v in m.items()}, *sorted(worn))
        if "_modelled" in face:                     # tools/head_model.py seats the hats on these itself
            continue
        if "--check" not in sys.argv and set(worn) - set(BAND):
            data = under(face, m, {k: v for k, v in fit[face].items() if k in worn})
            hatted[face] = write_model("native_human", h.read(f"resource/native_human/{face}.pm"), face + "_hatted", data)
    if "--check" in sys.argv:
        return
    result = {}
    for face, worn in items.items():
        if "_modelled" in face:
            result[face] = tailor["hatFits"].get(face, {})
            continue
        result[face] = {"face": hatted[face]} if face in hatted else {}
        for kind in sorted(worn):
            result[face][kind] = fit[face][kind]
            if kind in BAND:
                source = f"native_tailoring/trav_gendo_{kind}_approved_brow"
                result[face][kind] = write_model("native_tailoring", h.read(f"resource/{source}.pm"),
                                                 f"{face.replace('_portrait_face', '')}_{kind}_wrap",
                                                 wrap(face, measure(face), kind, fit[face][kind], source))
    for key, face in playable().items():
        if f"{key}:A114" in tailor["maskFits"] or "_modelled" in face:
            continue
        if face in result:
            result[face]["mask"] = mask_fit(face)
        result.setdefault(face, {}).update({item: eye_mask_fit(face, item) for item in HOLES})
    path = h.PROJECT / "resource/native_human/index.json"
    text = path.read_bytes().decode()
    index = json.loads(text)
    for (key, slot), (name, kind) in own.items():
        face, source = humans[key]["face"], "native_human/" + name
        if kind == "mask":
            data = cover(face, source)
        elif kind == "linen":
            data = wrap(face, measure(face), kind, fit[face][kind], source)
        else:
            model, _ = h.mesh(source)
            data = h.Mesh(bytes(model.data))
            data.stream[h.POSITION][:] = model.points * fit[face][kind][:3] + fit[face][kind][3:]
        record = index[key]
        old = f'"{key}": ' + json.dumps(record, indent=2, ensure_ascii=False).replace("\n", "\n  ")
        assert text.count(old) == 1, key
        record[slot] = write_model("native_human", h.read(f"resource/{source}.pm"), name + "_fit", data)
        if kind not in ("mask", "linen"):
            record["hatFace"] = hatted[face]
        text = text.replace(old, f'"{key}": ' + json.dumps(record, indent=2, ensure_ascii=False).replace("\n", "\n  "))
    assert json.loads(text) == index
    path.write_bytes(text.encode())
    dye_bands()
    path = h.PROJECT / "resource/native_tailoring/index.json"
    path.write_bytes(put(path.read_bytes().decode(), "hatFits", result,
                         lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))).encode())


if __name__ == "__main__":
    main()
