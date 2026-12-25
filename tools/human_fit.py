"""Read, pose and draw the native human models offline (no engine, no Blender).

Shared by human_fit_check.py (measurements and contact sheets) and human_fit_repair.py. Points are engine space:
x forward, y up, z to the side (N arm positive), in model units; a person is about 113 units tall.
"""
from functools import lru_cache
import json
from pathlib import Path
import re
import struct
import sys
import tempfile
import zlib

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import motfile  # noqa: E402

PROJECT = HERE.parent / "_tools/rpgcobo-tool/project"
TYPES = {1: ">f4", 2: ">f2", 3: ">u2", 4: ">i2", 5: "u1", 6: "i1", 7: ">u4", 8: ">i4"}
POSITION, NORMAL, COLOR, UV, WIDX, WEIGHT = 0, 1, 2, 4, 6, 7
# Bones RokuganNativeChara.sk widens on player bodies (widthStretchJoints).
STRETCH = {"pelvis", "spine", "chest", "collarN", "collarF", "upperN", "upperF", "foreN", "foreF",
           "thighN", "thighF", "shinN", "shinF", "footN", "footF"}


@lru_cache(None)
def packs():
    index = json.loads((PROJECT / "rtpacks/active.json").read_bytes())
    return PROJECT / "rtpacks" / index["generation"], index["entries"]


def exists(name):
    return name in packs()[1] or (PROJECT / name).is_file()


def read(name):
    """An asset as the game sees it: the pack wins over a loose file of the same name."""
    folder, entries = packs()
    if name not in entries:
        return (PROJECT / name).read_bytes()
    entry = entries[name]
    with (folder / entry[0]).open("rb") as stream:
        stream.seek(entry[1])
        return zlib.decompress(stream.read(entry[2]))


@lru_cache(None)
def table(name):
    return json.loads((PROJECT / "resource" / name).read_bytes())


class Mesh:
    """A .mdl file. Streams are views into the file's bytes, so positions and weights can be edited in place."""

    def __init__(self, data):
        self.data = bytearray(data)
        assert self.data[:4] == b"SMDL"
        o, count = 10, self.data[9]
        o += 4
        self.stream = {}
        for _ in range(count):
            attr, kind, normal, elems, _, _ = self.data[o:o + 6]
            _, n = struct.unpack_from(">ii", self.data, o + 6)
            o += 14
            view = np.frombuffer(self.data, TYPES[kind], n * elems, o).reshape(n, elems)
            self.stream[attr] = view
            o += view.nbytes
        o += 4
        self.faces = []
        n, o = self.data[o], o + 1
        self.face_offsets = [o]
        for _ in range(n):
            kind = self.data[o + 3]
            size, length = struct.unpack_from(">ii", self.data, o + 4)
            self.faces.append(np.frombuffer(self.data, TYPES[kind], length, o + 12).reshape(-1, 3))
            o += 12 + size + 4
            self.face_offsets.append(o)
        o += 4
        n, o = self.data[o], o + 1
        self.bones = []
        for _ in range(n):
            size = struct.unpack_from(">H", self.data, o)[0]
            self.bones.append(self.data[o + 2:o + 2 + size].decode())
            o += 2 + size
        self.bones_end = o

    def under(self, data):
        """Apply native_human/under/*.tri as wearUnder does. Keep the shared mesh untouched."""
        if not data or data[0] != len(self.faces):
            return self
        o = 1
        blocks = [self.data[:self.face_offsets[0]]]
        for start, end in zip(self.face_offsets, self.face_offsets[1:]):
            kind, o = data[o], o + 1
            if kind == 2:
                blocks.append(self.data[start:end])
            elif kind == 0:
                blocks.append(self.data[start:start + 4] + bytes(12))
            elif kind == 1:
                size, length = struct.unpack_from(">II", data, o + 4)
                if data[o + 3] not in (3, 7) or length % 3 or size != length * (2 if data[o + 3] == 3 else 4):
                    raise ValueError("Invalid under-body index buffer")
                blocks.append(data[o:o + 16 + size])
                o += 16 + size
            else:
                raise ValueError("Unknown under-body surface type")
        if o != len(data):
            raise ValueError("Incorrect under-body byte count")
        result = Mesh(b"".join(blocks + [self.data[self.face_offsets[-1]:]]))
        if any(len(f) and f.max() >= len(result.stream[POSITION]) for f in result.faces):
            raise ValueError("Under-body mask belongs to a different mesh")
        return result

    @property
    def points(self):
        return self.stream[POSITION].astype(float)

    def weights(self):
        """Vertex x bone weight matrix (columns follow self.bones)."""
        n = len(self.stream[POSITION])
        full = np.zeros((n, len(self.bones)))
        if WIDX not in self.stream:
            return full
        rows = np.arange(n)
        for i in range(4):
            np.add.at(full, (rows, self.stream[WIDX][:, i]), self.stream[WEIGHT][:, i] / 255)
        return full / np.maximum(full.sum(1, keepdims=True), 1e-9)

    def set_weights(self, full, rows=None):
        rows = np.arange(len(full)) if rows is None else rows
        order = np.argsort(-full[rows], axis=1)[:, :4]
        value = np.take_along_axis(full[rows], order, 1)
        value /= value.sum(1, keepdims=True)
        whole = np.floor(value * 255).astype(int)
        whole[:, 0] += 255 - whole.sum(1)
        order[whole == 0] = 0
        self.stream[WIDX][rows] = order
        self.stream[WEIGHT][rows] = whole


@lru_cache(400)
def mesh(path):
    """The mesh and materials of a .pm asset ("native_human/x")."""
    text = read(f"resource/{path}.pm").decode("utf8").replace("\r", "")
    folder = path.rsplit("/", 1)[0]
    model = Mesh(read(f"resource/{folder}/" + re.search(r'modeldata = "([^"]+)"', text)[1]))
    materials = []
    for block in re.findall(r"\{([^{}]*)\}", text[text.index("material"):]):
        value = dict(re.findall(r"^\s*(\w+) = (.+?),?\s*$", block, re.M))
        texture = value.get("texture0", "null").strip('"')
        materials.append({"name": value.get("name", "").strip('"'), "color": int(value.get("basecol", "0xffffffff"), 16),
                          "texture": None if texture == "null" else f"resource/{folder}/{texture}",
                          "alpha": "alphatest" in value})
    return model, materials


@lru_cache(None)
def motion(path):
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "m.mot"
        file.write_bytes(read(f"resource/{path}.mot"))
        return motfile.load(file)["parts"]


def matrix(key):
    w, x, y, z = np.array(key["q"]) / max(1e-9, np.linalg.norm(key["q"]))
    m = np.eye(4)
    m[:3, :3] = np.array(((1 - 2*y*y - 2*z*z, 2*x*y + 2*w*z, 2*x*z - 2*w*y),
                          (2*x*y - 2*w*z, 1 - 2*x*x - 2*z*z, 2*y*z + 2*w*x),
                          (2*x*z + 2*w*y, 2*y*z - 2*w*x, 1 - 2*x*x - 2*y*y))) * np.array(key["s"])[:, None]
    m[3, :3] = key["p"]
    return m


@lru_cache(None)
def bind():
    return {p["name"]: p["bind"] for p in motion("native_chara/motion_pole")}


@lru_cache(4000)
def frame(path, index):
    """World matrices of every bone at one frame of a motion bank."""
    parts = motion(path)
    world = {}
    by_id = {}
    for p in parts:
        k = p["keys"][min(max(index - p["start"], 0), len(p["keys"]) - 1)]
        m = matrix(k)
        if p["parent"] >= 0:
            m = m @ by_id[p["parent"]]
        by_id[p["id"]] = world[p["name"]] = m
    return world


def skin(points, weights, bones, world, width=1., rigid=False):
    if world is None:
        return points * (width, 1, width)
    out = np.zeros_like(points)
    rest = bind()
    ones = np.column_stack((points, np.ones(len(points))))
    for i, name in enumerate(bones):
        use = weights[:, i] > 0
        if not use.any() or name not in rest:
            continue
        m = world.get(name, rest[name]).copy()
        if width != 1:
            if not rigid and name in STRETCH:
                m[:3, 0] *= width
                m[:3, 2] *= width
            m[3, 0] *= width
            m[3, 2] *= width
        m = np.linalg.inv(rest[name]) @ m
        out[use] += weights[use, i:i + 1] * (ones[use] @ m)[:, :3]
    return out


# ---- who wears what (RokuganNativeChara.sk setNative / setFoe, RokuganLook clothingFor) ----

TAILOR, HUMAN, ORNAMENT, GEAR = "native_tailoring/", "native_human/", "native_ornament/", "native_gear/"


BANNED = {"A100": "A127", "A128": "A111"}       # old meshes; these items wear another one now (paint_outfits.py)
BEFORE = []      # not empty: show the outfits without their repaired geometry


def tailored(category, key):
    record = table("native_tailoring/index.json")[category].get(key) if key else None
    if category == "defaults" and record and record["mesh"][:4] in BANNED:
        clan = record.get("clan") or "ronin"
        record = table("native_tailoring/index.json")["items"][BANNED[record["mesh"][:4]]] | {"clan": clan}
    if category == "items" and key in BANNED:
        record = table("native_tailoring/index.json")["items"][BANNED[key]]
    if record and exists(f"resource/{TAILOR}{record['mesh']}.pm"):
        return record
    return None


def tailored_part(record, clan, role):
    texture = None
    if record.get("dyed"):
        texture = f"resource/{TAILOR}tex/{clan}/{record.get('palette') or record['mesh']}.png"
        texture = texture if exists(texture) else None
    repaired = {} if BEFORE else table("native_tailoring/index.json").get("repaired", {})
    return {"path": TAILOR + repaired.get(record["mesh"], record["mesh"]), "role": role, "texture": texture, "cover": bool(record.get("coverCore")),
            "throat": bool(record.get("showThroat"))}


def part(path, role, texture=None):
    return {"path": path, "role": role, "texture": texture}


def hat_fit(face, kind):
    """How the game seats a shared hat on this head, and the face with its hair pressed under it (human_fit_hats.py)."""
    fit = {} if BEFORE else table("native_tailoring/index.json").get("hatFits", {}).get(face, {})
    own = fit.get("faces", {}).get(kind) or fit.get("face")            # a head may have one face for hats and another for helmets
    return fit.get(kind), own if kind in fit and kind not in ("A143", "A172") else None


def sewn_choice(record, clan, skin, dye_key=None):
    """Match RokuganNativeChara.sk sewnChoice and sewnLook for one native skin."""
    sewn = table("native_tailoring/index.json").get("sewn", {})
    kinds = sewn.get(record["mesh"])
    if kinds and record.get("palette") == "A100_road":
        kinds = sewn.get("A100")
    wear = (kinds or {}).get(clan) or (kinds or {}).get("ronin")
    if not wear:
        return None
    body = table("native_human/under/index.json").get(skin, "")
    female = any(s in body for s in ("female", "sayo", "mitsue", "yosai", "grandmother"))
    looks = wear["f" if female else "m"]
    who = dye_key or skin or ""
    code = 7
    for c in who:
        code = (code * 31 + ord(c)) & 0x7fffffff
    look = looks[0 if who.startswith("trav_") else (code >> 3) % len(looks)]
    model = look[3] if len(look) > 3 else look[0]
    if exists(f"resource/{TAILOR}{look[0]}.pm") and exists(f"resource/{TAILOR}{model}.mdl"):
        return look
    return None


def live_outfit(record, clan, body, dye_key=None):
    """Resolve the renderer's actual garment and skin mask, including clan-specific armour PM files."""
    skin = body["path"].split("/")[-1]
    look = sewn_choice(record, clan, skin, dye_key)
    if look:
        model = look[3] if len(look) > 3 else look[0]
        outfit = part(TAILOR + look[0], "outfit")
        outfit["cloth"] = [f"resource/{TAILOR}cloth/{name}_srgb.png" for name in look[1:3]]
    else:
        outfit = tailored_part(record, clan, "outfit")
        model = outfit["path"].split("/")[-1]
    if model.startswith("mawashi_"):
        # The sleeveless top only needs the underarm join.
        if model == "mawashi_cords_m":
            return outfit
        model = "sumai_shoulders"
    base = table("native_human/under/index.json").get(skin)
    mask = f"resource/{HUMAN}under/{model}~{base}.tri"
    if base and exists(mask) and read(mask)[0] == len(mesh(body["path"])[0].faces):
        body["under"] = mask
        outfit["cover"] = False
    return outfit


def game_person(key, wear=None, foe=False, dye_key=None):
    """Runtime outfit variant. Keep person() unchanged for tools which explicitly repair old assets."""
    return person(key, wear, foe, runtime=True, dye_key=dye_key)


def person(key, wear=None, foe=False, *, runtime=False, dye_key=None):
    """The parts the game draws for a character. wear: None (an NPC) or {"body","head","mask","cape","costume"}."""
    human = table("native_human/index.json").get(key)
    if not human:
        return None
    parts = [part(HUMAN + human.get("skin", key), "body")]
    defaults, clan = tailored("defaults", key), table("native_gear/gear.json")["palettes"].get(key)
    if runtime:
        index = table("native_tailoring/index.json")
        defaults = index["defaults"].get(key)
        if defaults and defaults["mesh"][:4] in BANNED:
            defaults = index["items"][defaults["mesh"][:4]] | {"clan": defaults.get("clan") or "ronin"}
        clan = (defaults or {}).get("clan") if foe else (wear or {}).get("clan") or clan
        clan = clan or "ronin"
    else:
        clan = (defaults or {}).get("clan") or clan or "ronin"
    outfit, head, hat_face = defaults, None, human.get("hatFace") if foe else None
    fit = None
    ornaments = table("native_ornament/index.json").get(key, [])
    if wear and wear.get("costume"):
        outfit = tailored("costumes", wear["costume"])
    elif wear and wear.get("body") and (runtime or wear["body"] != "A100") and (defaults or {}).get("starterItem") != wear["body"]:
        item = index["items"].get(wear["body"]) if runtime else tailored("items", wear["body"])
        outfit = tailored("wearerBodyFits", f"{key}:{wear['body']}") or item
        if key == "side_yosai" and wear["body"] == "A111":
            outfit = None
            parts.append(part("native_chara/side_yosai_outfit", "outfit"))
    if runtime and outfit and not all(exists(f"resource/{TAILOR}{outfit['mesh']}.{ext}") for ext in ("pm", "mdl")):
        outfit = None
    if outfit:
        parts.append(live_outfit(outfit, clan, parts[0], dye_key) if runtime else tailored_part(outfit, clan, "outfit"))
    elif foe and human.get("outfit"):
        parts.append(part(HUMAN + human["outfit"], "outfit"))
    elif not foe and not any(p["role"] == "outfit" for p in parts):
        parts.append(part(f"native_chara/{key}_outfit", "outfit"))
    if foe:
        item = human.get("hatItem")
        head = item and tailored("headFits", f"{key}:{item}")
        if item and not head:
            head = tailored("items", item)
            fit, hat_face = hat_fit(human["face"], item)
        if not head and human.get("hat"):
            parts.append(part(HUMAN + human["hat"], "hat"))
    elif wear:
        if wear.get("costumeHead"):
            head = tailored("costumeHeads", wear["costumeHead"])
            fit = (head or {}).get("fit")
        elif wear.get("head"):
            head = tailored("headFits", f"{key}:{wear['head']}")
            if not head:
                head = tailored("items", wear["head"])
                fit, hat_face = hat_fit(human["face"], wear["head"])
        if wear.get("mask"):
            own = tailored("maskFits", f"{key}:{wear['mask']}")
            mask = own or tailored("items", wear["mask"])
            if mask:
                parts.append(tailored_part(mask, clan, "mask") |
                             {"fit": None if own else hat_fit(human["face"], wear["mask"])[0] or hat_fit(human["face"], "mask")[0]})
        if wear.get("cape"):
            cape = tailored("items", wear["cape"])
            if cape:
                parts.append(tailored_part(cape, clan, "cape"))
    if head:
        parts.append(tailored_part(head, clan, "hat") | ({"path": TAILOR + fit} if isinstance(fit, str) else {"fit": fit}))
        hat_face = head.get("face") or hat_face
    hatted = any(p["role"] == "hat" for p in parts)
    face = human["face"]
    if hatted and hat_face and exists(f"resource/{HUMAN}{hat_face}.pm"):
        face = hat_face
    parts.append(part(HUMAN + face, "face"))
    fitted_band = False
    if not foe and "_portrait_face" in face:
        for item in human.get("portraitAccessories", []):
            if item.get("headwear") and hatted:
                continue
            parts.append(part(HUMAN + item["mesh"], "accessory" if item.get("headwear") else "ornament"))
            fitted_band |= bool(item.get("replacesHeadband"))
    if not foe and not wear and human.get("headband") and not fitted_band:
        parts.append(part(HUMAN + human["headband"], "accessory"))
    if foe and human.get("mask"):
        parts.append(part(HUMAN + human["mask"], "mask"))
    if not foe and not wear and human.get("portraitMask"):
        parts.append(part(HUMAN + human["portraitMask"], "mask"))
    for role in ornaments:
        if role in ("ink", "flower_comb") and exists(f"resource/{ORNAMENT}{key}_{role}.pm"):
            parts.append(part(f"{ORNAMENT}{key}_{role}", "accessory" if role == "flower_comb" else "ornament"))
    return [p for p in parts if exists(f"resource/{p['path']}.pm")]


def people():
    """Every human character: {key: is_foe}."""
    humans, foes = table("native_human/index.json"), table("native_foe/index.json")
    return {key: key not in table("native_chara/roster.json") and key in foes for key in humans}


# ---- poses ----

ARM = ("upper", "fore", "hand", "thumb", "index", "middle", "ring", "little")


def swing(angles, base=None):
    """Bind pose (or a motion frame) with each arm turned at the shoulder: (forward, out) degrees, then elbow bend."""
    world = {k: v.copy() for k, v in (base or bind()).items()}
    forward, out, bend = np.radians(angles)
    for side, sign in (("N", -1), ("F", 1)):
        def turn(names, pivot, m):
            shift, back = np.eye(4), np.eye(4)
            shift[3, :3], back[3, :3] = -pivot, pivot
            for name in names:
                if name in world:
                    world[name] = world[name] @ shift @ m @ back
        chain = [n for n in world if n.startswith(ARM) and side in n[-2:]]
        c, s = np.cos(bend), np.sin(bend)
        turn([n for n in chain if not n.startswith("upper")], world["fore" + side][3, :3],
             np.array(((c, -s, 0, 0), (s, c, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1.))).T @ np.eye(4))
        c, s = np.cos(forward), np.sin(forward)
        first = np.array(((c, -s, 0, 0), (s, c, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1.))).T
        c, s = np.cos(out), np.sin(out) * sign
        second = np.array(((1, 0, 0, 0), (0, c, -s, 0), (0, s, c, 0), (0, 0, 0, 1.))).T
        turn(chain, world["upper" + side][3, :3], first @ second)
    return world


POSES = {"rest": (0, 0, 0), "raised": (0, 100, 0), "forward": (80, 0, 0), "up": (150, 10, 0)}


# ---- drawing ----

@lru_cache(600)
def texture(name):
    from PIL import Image
    import io
    image = Image.open(io.BytesIO(read(name))).convert("RGB")
    image.thumbnail((512, 512))
    return np.asarray(image, float) / 255


def triangles(parts, world, width=1.):
    """Posed triangles with a colour each, for draw()."""
    out = []
    sumai = any(p["path"].startswith(TAILOR + "mawashi_") for p in parts)
    covered = not sumai and any(p.get("cover") for p in parts)
    throat = any(p.get("throat") for p in parts)
    for p in parts:
        model, materials = mesh(p["path"])
        if p.get("under"):
            model = model.under(read(p["under"]))
        rigid = p["role"] in ("face", "hat", "mask", "weapon") or p["path"].endswith("headband")
        fit = p.get("fit") or (1, 1, 1, 0, 0, 0)
        points = skin(model.points * fit[:3] + fit[3:], model.weights(), model.bones, world, width, rigid)
        for i, (face, material) in enumerate(zip(model.faces, materials)):
            label = material["name"]
            if sumai and p["role"] == "body" and label == "cece8de_wrap":
                continue
            if p["role"] == "body" and covered and (label.endswith(("_core", "_wrap")) or
                                                    label.endswith("_throat") and not throat):
                continue
            color = np.array([(material["color"] >> s & 255) / 255 for s in (24, 16, 8)]) ** (1 / 2.2)
            source = p["texture"] if i == 0 and p.get("texture") else material["texture"]
            if i < len(p.get("cloth", [])) and exists(p["cloth"][i]):
                source = p["cloth"][i]
            rgb = np.broadcast_to(color, (len(face), 3))
            if source and UV in model.stream and exists(source):
                atlas = texture(source)
                uv = model.stream[UV].astype(float)[:, :2]
                if model.stream[UV].dtype.kind == "u":
                    uv = uv / 65535
                uv = uv[face].mean(1) % 1
                rgb = atlas[(uv[:, 1] * (atlas.shape[0] - 1)).astype(int), (uv[:, 0] * (atlas.shape[1] - 1)).astype(int)] * color
            if "tint" in p:
                rgb = p["tint"][face].mean(1)
            out.append((points[face], rgb))
    return out


def draw(tris, yaw=0., size=(220, 330), center=(0, 60, 0), scale=2.4, pitch=0.):
    """A z-buffered picture. yaw 0 looks at the front of the person; 90 at the N side."""
    w, h = size
    a, b = np.radians(yaw), np.radians(pitch)
    eye = np.array((np.cos(a) * np.cos(b), np.sin(b), -np.sin(a) * np.cos(b)))
    right = np.array((-np.sin(a), 0, -np.cos(a)))
    up = np.cross(right, eye) * -1
    up = up if up[1] > 0 else -up
    light = eye * .75 + up * .55 + right * .3
    light /= np.linalg.norm(light)
    spots, depths, colors = [], [], []
    for tri, rgb in tris:
        q = tri - np.asarray(center)
        n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        shade = .42 + .62 * np.abs(n @ light)
        x, y, z = w / 2 + q @ right * scale, h / 2 - q @ up * scale, q @ eye
        edge = np.maximum(np.ptp(x, axis=1), np.ptp(y, axis=1))
        steps = np.clip(np.ceil(edge * 1.3).astype(int) + 1, 1, 200)
        rgb = np.clip(rgb * shade[:, None], 0, 1)
        for k in np.unique(steps):
            at = np.flatnonzero(steps == k)
            i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1))
            keep = i + j <= k
            u, v = i[keep] / k, j[keep] / k
            bary = np.stack((1 - u - v, u, v))
            px, py = (x[at] @ bary).astype(int), (y[at] @ bary).astype(int)
            ok = (px >= 0) & (px < w) & (py >= 0) & (py < h)
            spots.append((py * w + px)[ok])
            depths.append((z[at] @ bary)[ok])
            colors.append(np.broadcast_to(rgb[at][:, None], (*px.shape, 3))[ok])
    image = np.full((h * w, 3), (.33, .37, .42))
    if spots:
        spots, depths, colors = map(np.concatenate, (spots, depths, colors))
        order = np.argsort(depths, kind="stable")
        image[spots[order]] = colors[order]
    return (np.clip(image, 0, 1) * 255).astype(np.uint8).reshape(h, w, 3)
