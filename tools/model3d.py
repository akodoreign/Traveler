"""Skinned 3-D character built around our pixel art.

Every body volume is lofted from the drawn silhouettes (front width, side depth), so the mesh is
the 3-D shape the drawings describe; each face is then textured by projecting the view whose
direction best matches its normal. Volumes are weighted to a full human skeleton (hip, waist,
chest, neck, head, arms with elbows, legs with knees, feet, hair, item sockets), so the engine
animates one mesh through bones instead of swapping frames.

The model is written as tools/out/model3d/<key>.json + <key>.png and assembled, rendered and
exported by tools/blender/build_chara.py.

py -3.12 -E tools\\model3d.py trav_natsuko
Model space: sprite pixels, Z up, the character faces -Y, +X is the character's left.
"""
import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import rig3d

OUT = rig3d.ROOT / "tools" / "out" / "model3d"
WORLD = .4002 / 28                  # engine units per sprite pixel: the field sprite's scale / BASERESO
DENSITY = 4                         # texels per sprite pixel (the head keeps the art's own resolution)
SEG = 32                            # vertices per ring

# Joint heights in sprite pixels. The drawn torso ends in the kusazuri skirt at the obi; the pelvis
# (hips, seat, crotch) is a volume of its own below it, so the legs socket into hips instead of
# hanging from the ribs.
Z = dict(sole=0., ankle=12.4, knee=33.6, hip=55., crotch=47., root=60., waist=66., chest=72.,
         shoulder=80., neck=86.)
SHOULDER_WIDEN = 1.22               # broader shoulders than the drawn torso
HIP_X, SHOULDER_X = 4.8, 9.8
# Landmarks read off the head drawings (art rows/cols): the eyes and chin register front and side views.
HEAD_MARKS = {
    "trav_natsuko": dict(front_eye=195, front_chin=267, face_col=116, collar_col=111,
                         side_eye=137, side_chin=200, skull_y=.6,
                         collar_top_row=285, v_row=345, v_half=3.7, v_z=82.4, side_collar_rows=(198, 262), drop=3.2,
                         side_face_col=250, side_ear_front=218, side_ear_bottom=166, side_lock_reach=15, side_nape_reach=64),
}


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0., 1.)
    return t * t * (3 - 2 * t)


def extent(alpha, row, smooth=2):
    """Opaque column span around an art row (median of nearby rows, robust to tassels)."""
    rows = [r for r in range(int(round(row)) - smooth, int(round(row)) + smooth + 1) if 0 <= r < alpha.shape[0]]
    spans = [np.nonzero(alpha[r])[0] for r in rows]
    spans = [(s.min(), s.max() + 1) for s in spans if len(s)]
    if not spans:
        return None
    return tuple(float(np.median([s[i] for s in spans])) for i in (0, 1))


def is_skin(px):
    r, g, b, a = (px[..., i].astype(int) for i in range(4))
    return (a > 0) & (r > 120) & (r > g * 1.25) & (g > b * 1.05)


def skin_over(part, rows, face_col, reach, side=False):
    """A copy of a head drawing with skin painted over the hair locks and gaps beside the face.

    The locks hang in front of the cheeks in the drawings, but the model gives them cards of their own; on the
    skull they would paint hair onto the cheeks and jaw. Each row's face skin run (the one through face_col)
    is extended outward by `reach(row)` pixels with the colour at its edge. A profile drawing only extends
    toward the back of the head.
    """
    px = part.pixels.copy()
    skin = is_skin(px)
    jobs = []
    if not side:
        # The face as one connected area, so the mouth and nose lines don't split its rows.
        _, comp = cv2.connectedComponents(skin.astype(np.uint8), connectivity=4)
        mid = rows[len(rows) // 2]
        face = comp == comp[mid, face_col]
    for r in rows:
        line = skin[r]
        if not side:
            cs = np.nonzero(face[r])[0]
            if not len(cs):
                continue
            lo, hi = int(cs.min()), int(cs.max())
        else:
            c = face_col if line[face_col] else None
            if c is None:
                hits = np.nonzero(line)[0]
                if not len(hits):
                    continue
                c = int(hits[np.argmin(abs(hits - face_col))])
            lo, hi = c, c
            while lo > 0 and line[lo - 1]:
                lo -= 1
            while hi < len(line) - 1 and line[hi + 1]:
                hi += 1
        lo_reach, hi_reach = reach(r)
        for edge, step, n in ([(lo, -1, lo_reach)] if side else [(lo, -1, lo_reach), (hi, 1, hi_reach)]):
            # sampled a few pixels inside the face, clear of its outline
            a, b = sorted((edge - step * 4, edge - step * 10))
            jobs.append((r, edge, step, n, px[r, a:b + 1, :3].reshape(-1, 3).mean(0)))
    # Smoothed down the rows, so the new skin has no per-row stripes.
    for step in (-1, 1):
        js = [j for j in jobs if j[2] == step]
        if not js:
            continue
        cols = np.array([j[4] for j in js])
        cols = cv2.GaussianBlur(cols[:, None, :].astype(np.float32), (1, 9), 0)[:, 0, :]
        for (r, edge, _, n, _), colour in zip(js, cols):
            for k in range(-2, int(n) + 1):
                cc = edge + step * k
                if not 0 <= cc < px.shape[1]:
                    break
                if not (side and k > 0 and skin[r, cc]):      # the ear stays drawn
                    px[r, cc, :3], px[r, cc, 3] = colour.astype(np.uint8), 255
    return rig3d.Part(px, part.anchor, part.sockets, part.scale)


def profile_blank(part, rows, col_from):
    """The profile drawing with its eye, brow, nose and mouth painted out in skin.

    The face's features come from the front drawing; profile features projected onto the model's cheek
    would read as a second pair of eyes.
    """
    px = part.pixels.copy()
    skin = is_skin(px).astype(np.float32)
    rgb = px[..., :3].astype(np.float32)
    k = (0, 0)
    tone = cv2.GaussianBlur(rgb * skin[..., None], k, 6) / np.maximum(cv2.GaussianBlur(skin, k, 6), 1e-3)[..., None]
    alpha = px[..., 3] > 0
    for r in rows:
        cs = np.nonzero(alpha[r, col_from:])[0]
        if len(cs):
            hi = col_from + cs.max()
            px[r, col_from:hi + 1, :3] = np.clip(tone[r, col_from:hi + 1], 0, 255).astype(np.uint8)
            px[r, col_from:hi + 1, 3] = 255
    return rig3d.Part(px, part.anchor, part.sockets, part.scale)


class Source:
    """A drawn view of one body part and how model space lands on it."""

    def __init__(self, part, rows, col0, sx, flip=False, bleed=True, h0=0., native=False):
        self.part, self.flip, self.bleed, self.h0, self.native = part, flip, bleed, h0, native
        self.alpha = part.pixels[..., 3] > 0
        (z0, r0), (z1, r1) = rows                 # two model heights and the art rows they fall on
        self.k = (r1 - r0) / (z1 - z0)
        self.r0, self.z0, self.col0, self.sx = r0, z0, col0, sx

    def row(self, z):
        return self.r0 + (z - self.z0) * self.k

    def span(self, z):
        e = extent(self.alpha, self.row(z))
        if e is None:
            return None
        lo, hi = ((e[0] - self.col0) * self.sx, (e[1] - self.col0) * self.sx)
        return (-hi, -lo) if self.flip else (lo, hi)

    def uv(self, h, z):
        """Art pixel of a model point given its horizontal coordinate along this view's screen axis."""
        h -= self.h0
        return self.col0 + (-h if self.flip else h) / self.sx, self.row(z)


class Mesh:
    def __init__(self):
        self.v, self.faces, self.groups, self.weights = [], [], [], []

    def add(self, verts, faces, weights, sources, group, axis_y=None):
        """weights: per vertex {bone: w}. sources: view -> Source. group tags faces for the atlas."""
        base = len(self.v)
        self.v += [tuple(map(float, p)) for p in verts]
        self.weights += weights
        for f in faces:
            self.faces.append(([base + i for i in f], sources, group))


def ring(cx, cy, a, b, z, n=SEG, power=2.6):
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    x = np.sign(c) * np.abs(c) ** (2 / power)
    y = np.sign(s) * np.abs(s) ** (2 / power)
    return [(cx + a * xi, cy + b * yi, z) for xi, yi in zip(x, y)]


def head_ring(z, yf, depth, a_front, a_back, tilt, n=SEG):
    """Head cross-section: flatter in front (the face), rounder behind, narrowing toward the chin,
    and tilted so the jaw line rises from the chin to the ears."""
    pts = []
    for t in np.linspace(0, 2 * math.pi, n, endpoint=False):
        c, s = math.cos(t), math.sin(t)
        p = 3.2 if s < 0 else 2.3
        ex = math.copysign(abs(c) ** (2 / p), c)
        ey = math.copysign(abs(s) ** (2 / p), s)
        v = (ey + 1) / 2                     # 0 at the face, 1 at the back of the head
        a = a_front + (a_back - a_front) * float(smoothstep(0, 1, v))
        y = yf + depth * v
        pts.append((a * ex, y, z + tilt * (y - yf)))
    return pts


def loft(rings, cap_top=True, cap_bottom=True):
    """Quads between consecutive rings (listed bottom to top) plus fan caps."""
    n = len(rings[0])
    verts = [p for r in rings for p in r]
    faces = []
    for i in range(len(rings) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    if cap_bottom:
        c = len(verts)
        verts.append(tuple(np.mean(rings[0], axis=0)))
        faces += [(c, (j + 1) % n, j) for j in range(n)]
    if cap_top:
        c = len(verts)
        verts.append(tuple(np.mean(rings[-1], axis=0)))
        top = (len(rings) - 1) * n
        faces += [(c, top + j, top + (j + 1) % n) for j in range(n)]
    return verts, faces


def chain_weights(verts, joints):
    """joints: [(z, bone_below, bone_above, radius)] sorted; vertical limbs and torso blend by height."""
    out = []
    for _, _, z in verts:
        w = {}
        bone = joints[0][1]
        weight = {bone: 1.}
        for jz, below, above, r in joints:
            t = float(smoothstep(jz - r, jz + r, z))
            if t <= 0:
                continue
            total = weight.pop(below, 0.)
            weight[below] = total * (1 - t)
            weight[above] = weight.get(above, 0.) + total * t
        for k, v in weight.items():
            if v > 1e-3:
                w[k] = v
        s = sum(w.values())
        out.append({k: v / s for k, v in w.items()})
    return out


def spans(zs, a, b):
    """(z, span in a, span in b) per height; rows a drawing misses borrow the nearest drawn row."""
    rows = [(z, a.span(z), b.span(z)) for z in zs]
    good = [i for i, (_, x, y) in enumerate(rows) if x is not None and y is not None]
    return [(z, *rows[min(good, key=lambda g: abs(g - i))][1:]) for i, (z, _, _) in enumerate(rows)]


def heights(lo, hi, step):
    n = max(2, int(math.ceil((hi - lo) / step)) + 1)
    return np.linspace(lo, hi, n)


class Builder:
    def __init__(self, key):
        self.key = key
        spec = json.loads((rig3d.PROFILES / f"{key}.json").read_text(encoding="utf-8"))
        self.P = rig3d.load_parts(spec)
        self.mesh = Mesh()
        self.bones = {}
        self.torso_front = []

    # ---------------------------------------------------------------- skeleton
    def skeleton(self):
        z, b = Z, self.bones
        b["hip"] = ((0, 0, z["hip"] + 1), (0, 0, z["root"]), None)
        b["waist"] = ((0, 0, z["root"]), (0, 0, z["chest"]), "hip")
        b["body"] = ((0, 0, z["chest"]), (0, 0, z["neck"] - 1), "waist")
        b["neck"] = ((0, .5, z["neck"] - 1), (0, .3, z["neck"] + 4), "body")
        b["head"] = ((0, .3, z["neck"] + 4), (0, .3, z["neck"] + 24), "neck")
        b["hair"] = ((0, 6.5, z["neck"] + 18), (0, 9, z["neck"] - 8), "head")
        for side, sx in (("L", 1), ("R", -1)):
            x = SHOULDER_X * sx
            b[f"shoulder_{side}"] = ((sx * 2, 0, z["shoulder"] + 1), (x, 0, z["shoulder"]), "body")
            b[f"arm_{side}"] = ((x, 0, z["shoulder"]), (x, 0, self.elbow), f"shoulder_{side}")
            b[f"forearm_{side}"] = ((x, 0, self.elbow), (x, 0, self.wrist), f"arm_{side}")
            b[f"hand_{side}"] = ((x, 0, self.wrist), (x, 0, self.grip - 2), f"forearm_{side}")
            b[f"item_{side}"] = ((x, -.5, self.grip), (x, -6.5, self.grip), f"hand_{side}")
            hx = HIP_X * sx
            b[f"thigh_{side}"] = ((hx, 0, z["hip"]), (hx, 0, z["knee"]), "hip")
            b[f"shin_{side}"] = ((hx, 0, z["knee"]), (hx, 0, z["ankle"]), f"thigh_{side}")
            b[f"foot_{side}"] = ((hx, 0, z["ankle"]), (hx, -7, 1.5), f"shin_{side}")

    # ---------------------------------------------------------------- volumes
    def torso(self):
        P = self.P
        F, B, S = P["body_front"], P["body_back"], P["body"]
        zr, zn = Z["root"], Z["neck"]
        src = {
            "front": Source(F, ((zr, F.anchor[1]), (zn, F.sockets["neck"][1])), F.anchor[0], F.scale),
            "back": Source(B, ((zr, B.anchor[1]), (zn, B.sockets["neck"][1])), B.anchor[0], B.scale, flip=True),
            "side": Source(S, ((zr, S.anchor[1]), (zn, S.sockets["neck"][1])), S.anchor[0],
                           (zn - zr) / (S.anchor[1] - S.sockets["neck"][1]), flip=True),
        }
        # How far the drawing reaches below the obi (the kusazuri), in model pixels.
        bottom = max(zr - (F.pixels.shape[0] - 1 - F.anchor[1]) * F.scale, Z["crotch"] + 3)
        rings = []
        for z, fw, sd in spans(heights(bottom + .5, zn - 1.5, .9), src["front"], src["side"]):
            widen = 1 + (SHOULDER_WIDEN - 1) * smoothstep(Z["chest"], Z["shoulder"] - 1, z) \
                * (1 - smoothstep(Z["shoulder"] + 2, zn, z))
            a = (fw[1] - fw[0]) / 2 * widen
            cx = (fw[0] + fw[1]) / 2
            b = (sd[1] - sd[0]) / 2
            # side art: art +x is the character's front (-Y)
            rings.append(ring(cx, (sd[0] + sd[1]) / 2, a, b * .92, z))
            self.torso_cy = (sd[0] + sd[1]) / 2
            self.torso_front.append((z, (sd[0] + sd[1]) / 2 - b * .92))
        verts, faces = loft(rings)
        w = chain_weights(verts, [(Z["root"] + 2, "hip", "waist", 3.), (Z["chest"], "waist", "body", 4.),
                                  (zn + .5, "body", "neck", 1.5)])
        self.mesh.add(verts, faces, w, src, "torso")

    def pelvis(self):
        """Hips, seat and crotch: no drawing has them, so they wear the hakama top of the thigh art."""
        T = self.P["thigh_b"]
        s = (Z["hip"] - Z["knee"]) / (T.sockets["knee"][1] - T.anchor[1])
        src = {v: Source(T, ((Z["hip"] + 4, T.anchor[1]), (Z["knee"], T.sockets["knee"][1])), T.anchor[0], s,
                         flip=(v != "front")) for v in ("front", "back", "side")}
        for v in ("front", "back"):     # stretch the hakama cloth across the full hip width
            src[v].col0, src[v].sx = T.pixels.shape[1] / 2, 21. / T.pixels.shape[1]
        profile = [  # z, half width, half depth, y center
            (Z["crotch"] - 1, 4.0, 3.5, .3),
            (Z["crotch"] + 1, 7.6, 5.8, .4),
            (Z["hip"] - 2, 9.6, 6.8, .6),
            (Z["hip"] + 1, 10.2, 7.2, .7),
            (Z["hip"] + 4, 9.8, 7.0, .6),
            (Z["root"], 8.6, 6.4, .4),
            (Z["root"] + 3, 8.0, 6.0, .3),
        ]
        rings = [ring(0, cy, a, b, z, power=2.3) for z, a, b, cy in profile]
        verts, faces = loft(rings)
        w = []
        for x, _, z in verts:
            weight = {"hip": 1.}
            leg = "thigh_L" if x > 0 else "thigh_R"
            t = float(smoothstep(Z["crotch"] + 7, Z["crotch"] - 1, z)) * min(1., abs(x) / 4) * .6
            if t > 0:
                weight = {"hip": 1 - t, leg: t}
            w.append(weight)
        self.mesh.add(verts, faces, w, src, "pelvis")

    def leg(self, side):
        sx = 1 if side == "L" else -1
        T, Sh = self.P["thigh_b"], self.P["shin_b"]
        st = (Z["hip"] - Z["knee"]) / (T.sockets["knee"][1] - T.anchor[1])
        ss = (Z["knee"] - Z["ankle"]) / (Sh.sockets["ankle"][1] - Sh.anchor[1])
        thigh = Source(T, ((Z["hip"], T.anchor[1]), (Z["knee"], T.sockets["knee"][1])), T.anchor[0], st, flip=True)
        shin = Source(Sh, ((Z["knee"], Sh.anchor[1]), (Z["ankle"], Sh.sockets["ankle"][1])), Sh.anchor[0], ss, flip=True)
        hx = HIP_X * sx
        upper, lower = [], []
        for z in heights(Z["ankle"] - 1, Z["hip"] + 3, 1.0):
            src = thigh if z >= Z["knee"] else shin
            d = src.span(z) or src.span(Z["hip"] - 1)
            b = (d[1] - d[0]) / 2
            a = min(b * (.62 if z >= Z["knee"] else .7), 5.6 if z >= Z["knee"] else 3.6)
            r = ring(hx, (d[0] + d[1]) / 2, a, b, z)
            (upper if z >= Z["knee"] else lower).append(r)
        # Thigh and shin keep their own drawings; one tube keeps the knee closed when it bends.
        rings = lower + upper
        verts, faces = loft(rings)
        w = chain_weights(verts, [(Z["knee"], f"shin_{side}", f"thigh_{side}", 2.5),
                                  (Z["hip"] + 2, f"thigh_{side}", "hip", 2.)])
        base = len(self.mesh.v)
        self.mesh.add(verts, [], w, None, None)
        def facing(src, ratio, flip):
            # Front and back faces wear the same drawing, squeezed to the leg's narrower width.
            return Source(src.part, ((src.z0, src.r0), (src.z0 + 10, src.r0 + 10 * src.k)), src.col0,
                          src.sx * ratio, flip=flip, h0=hx)
        views = {src: {"front": facing(src, r, False), "back": facing(src, r, True), "side": src}
                 for src, r in ((thigh, .62), (shin, .7))}
        for f in faces:
            src = thigh if np.mean([verts[i][2] for i in f]) >= Z["knee"] else shin
            self.mesh.faces.append(([base + i for i in f], views[src], f"leg_{side}"))

    def foot(self, side):
        sx = 1 if side == "L" else -1
        Fp = self.P["foot_b"]
        s = Fp.scale
        alpha = Fp.pixels[..., 3] > 0
        bottom = np.nonzero(alpha.any(1))[0].max()
        k = (Z["ankle"] - Z["sole"]) / ((bottom - Fp.anchor[1]) * s)
        src = Source(Fp, ((Z["ankle"], Fp.anchor[1]), (Z["sole"], bottom)), Fp.anchor[0], s * k, flip=True)
        cols = np.nonzero(alpha.any(0))[0]
        rings = []
        # The foot is lofted heel to toe along -Y; each art column gives the sole-to-instep height.
        columns = np.linspace(cols.min() + 2, cols.max() - 1, 20)
        for n, c in enumerate(columns):
            rows = np.nonzero(alpha[:, int(c)])[0]
            if not len(rows):
                continue
            z_hi = src.z0 + (rows.min() - src.r0) / src.k
            z_lo = src.z0 + (rows.max() + 1 - src.r0) / src.k
            z_hi = min(z_hi, Z["ankle"] + 3)
            y = -(c - Fp.anchor[0]) * s * k
            half = 3.0 if y > -4 else 3.0 - (-(y) - 4) * .12
            if n in (0, len(columns) - 1):
                half *= .55
                z_mid = (z_lo + z_hi) / 2
                z_lo, z_hi = z_mid - (z_mid - z_lo) * .6, z_mid + (z_hi - z_mid) * .6
            ring_pts = []
            for j in range(SEG):
                t = 2 * math.pi * j / SEG
                ex = np.sign(math.cos(t)) * abs(math.cos(t)) ** (2 / 3.)
                ez = np.sign(math.sin(t)) * abs(math.sin(t)) ** (2 / 3.)
                ring_pts.append((HIP_X * sx + half * ex, y, (z_lo + z_hi) / 2 + (z_hi - z_lo) / 2 * ez))
            rings.append(ring_pts)
        verts, faces = loft(rings)
        w = []
        for x, y, z in verts:
            t = float(smoothstep(Z["ankle"] - 4, Z["ankle"] + 1, z)) * float(smoothstep(-3, 1, y))
            w.append({f"foot_{side}": 1 - t, f"shin_{side}": t} if t > 1e-3 else {f"foot_{side}": 1.})
        self.mesh.add(verts, faces, w, {"front": src, "back": src, "side": src, "foot": True}, f"foot_{side}")

    def arm(self, side):
        sx = 1 if side == "L" else -1
        # Seen from the front the character's left arm is on screen right.
        Fr = self.P["arm_front_right" if side == "L" else "arm_front_left"]
        Bk = self.P["arm_back_left" if side == "L" else "arm_back_right"]
        Sd = self.P["arm_f_relaxed"]
        zs = Z["shoulder"]

        def src(part, flip):
            a, e = part.anchor[1], part.sockets["elbow"][1]
            return Source(part, ((zs, a), (self.elbow, e)), part.anchor[0], (zs - self.elbow) / (e - a), flip=flip)

        front, back, sidev = src(Fr, False), src(Bk, True), src(Sd, True)
        x0 = SHOULDER_X * sx
        rings = []
        bottom = front.z0 + (np.nonzero(front.alpha.any(1))[0].max() - front.r0) / front.k
        for z, fw, sd in spans(heights(bottom + .6, zs + 3.5, .9), front, sidev):
            a, b = (fw[1] - fw[0]) / 2, (sd[1] - sd[0]) / 2
            rings.append(ring(x0 + (fw[0] + fw[1]) / 2, (sd[0] + sd[1]) / 2, a * .95, b * .9, z))
        verts, faces = loft(rings)
        w = chain_weights(verts, [(self.wrist, f"hand_{side}", f"forearm_{side}", 1.5),
                                  (self.elbow, f"forearm_{side}", f"arm_{side}", 2.),
                                  (zs - 1, f"arm_{side}", f"shoulder_{side}", 2.5)])
        # front/back art columns are relative to the arm, which sits at x0
        front.col0 -= x0 / front.sx
        back.col0 += x0 / back.sx
        self.mesh.add(verts, faces, w, {"front": front, "back": back, "side": sidev}, f"arm_{side}")

    def head(self):
        """Skull, face and jaw shaped on the drawn landmarks; the face wears the front art at full resolution.

        Both head drawings are registered on the eyes and the chin, so the features meet in 3/4 view.
        Rings below the eyes tilt up toward the back, following the jawline from the chin to the ears.
        """
        P = self.P
        Fh, Bh, Sh = P["head_front"], P["head_back"], P["head"]
        L = self.head_marks()
        zn = Z["neck"] - L["drop"]
        # The skull and throat wear lock-free copies of the drawings; the cards keep the originals.
        Fc = skin_over(Fh, range(L["front_eye"] + 5, L["front_chin"] - 4), L["face_col"], lambda r: (16, 16))
        Sc = skin_over(Sh, range(L["side_eye"] - 6, L["side_collar_rows"][0] - 3), L["side_face_col"],
                       lambda r: (L["side_lock_reach"] if r < L["side_ear_bottom"] else L["side_nape_reach"],) * 2,
                       side=True)
        Sc = profile_blank(Sc, range(L["side_eye"] - 14, L["side_chin"] + 1), L["side_ear_front"])
        front = Source(Fc, ((zn, Fh.anchor[1]), (zn + 10, Fh.anchor[1] - 10 / Fh.scale)), L["face_col"], Fh.scale,
                       native=True)
        back = Source(Bh, ((zn, Bh.anchor[1]), (zn + 10, Bh.anchor[1] - 10 / Bh.scale)), Bh.anchor[0], Bh.scale,
                      flip=True, native=True)
        side = Source(Sc, ((L["chin"], L["side_chin_row"]), (L["eye"], L["side_eye_row"])), Sh.anchor[0], Sh.scale,
                      flip=True, native=True)
        art_front = Source(Fh, ((zn, Fh.anchor[1]), (zn + 10, Fh.anchor[1] - 10 / Fh.scale)), L["face_col"],
                           Fh.scale, native=True)
        art_side = Source(Sh, ((L["chin"], L["side_chin_row"]), (L["eye"], L["side_eye_row"])), Sh.anchor[0],
                          Sh.scale, flip=True, native=True)
        self.head_src = front, back, side
        chin, eye = L["chin"], L["eye"]
        # z, half width at the face, half width at the back, depth, jaw tilt (rise per pixel of depth),
        # face front (y). The profile is near vertical, as a face is; the drawing supplies the features.
        table = np.array([
            (chin, 1.3, 4.0, 6.0, .60, -4.7),
            (chin + .8, 2.5, 4.7, 8.4, .48, -5.1),
            (chin + 2.3, 3.7, 5.4, 11.0, .30, -5.7),
            (chin + 4.1, 4.5, 6.0, 13.0, .14, -6.2),
            (eye, 5.1, 6.6, 14.3, 0., -6.6),
            (eye + 2.0, 5.8, 7.2, 15.2, 0., -7.0),
            (eye + 4.2, 7.0, 7.6, 16.0, 0., -7.6),
            (eye + 7.0, 7.3, 7.5, 16.0, 0., -7.3),
            (eye + 9.5, 6.7, 6.8, 14.5, 0., np.nan),
            (eye + 11.5, 5.3, 5.3, 11.5, 0., np.nan),
            (eye + 12.8, 3.5, 3.5, 7.4, 0., np.nan),
            (eye + 13.5, 1.0, 1.0, 2.4, 0., np.nan),
        ])
        zs = heights(table[0, 0], table[-1, 0], .3)
        col = lambda i: np.interp(zs, table[:, 0], table[:, i])
        af, ab, depth, tilt = col(1), col(2), col(3), col(4)
        # Above the bangs the skull rounds over a centre just behind the ears.
        known = ~np.isnan(table[:, 5])
        crown = table[known, 0].max()
        yc_top = L["skull_y"]
        prof = np.interp(zs, table[known, 0], table[known, 5])
        blend = smoothstep(crown - 2.5, crown + .5, zs)
        yf = prof * (1 - blend) + (yc_top - depth / 2) * blend
        rings, cut = [], {}
        for z, f, d, a0, a1, t in zip(zs, yf, depth, af, ab, tilt):
            rings.append(head_ring(z, f, d, a0, a1, t))
            cut[round(float(z), 2)] = f + d
        verts, faces = loft(rings)
        w = chain_weights(verts, [(chin - .5, "neck", "head", 1.)])
        # Only one drawing of the profile exists, so it may only paint behind the cheekbones; otherwise
        # its eye and mouth would land on both cheeks.
        self.mesh.add(verts, faces, w, {"front": front, "back": back, "side": side, "bias": 1.6, "side_y": -3.5},
                      "head")
        self.neck(front, back, side)
        self.collar(back, art_side)
        self.locks(art_front)
        self.ponytail(art_side, back, cut)

    def head_marks(self):
        """Eye and chin heights from the front drawing, and where the side drawing has them."""
        Fh, Sh = self.P["head_front"], self.P["head"]
        marks = HEAD_MARKS[self.key]
        z = lambda row: Z["neck"] - marks["drop"] + (Fh.anchor[1] - row) * Fh.scale
        return dict(marks, eye=z(marks["front_eye"]), chin=z(marks["front_chin"]), front_chin_row=marks["front_chin"],
                    collar_top=z(marks["collar_top_row"]), side_eye_row=marks["side_eye"],
                    side_chin_row=marks["side_chin"])

    def neck(self, front, back, side):
        """Throat flaring into the chest skin that shows inside the collar's V."""
        L = self.head_marks()
        chin = L["chin"]
        Fh = front.part
        # Below the chin outline: the jaw already wears it, the throat starts just under it.
        fr = Source(Fh, ((chin + .6, L["front_chin_row"] + 4), (L["v_z"], L["collar_top_row"] - 3)), front.col0,
                    front.sx * 2., native=True)          # skin only: the collar geometry draws the V
        tf = np.array(self.torso_front)
        rings = []
        for z in heights(L["v_z"] - 1.5, chin + 5.5, .35):
            t = float(smoothstep(Z["neck"] + 2.5, L["v_z"] + 1, z))     # 0 throat .. 1 chest
            a, b = 2.3 + 2.4 * t, 2.5 + 1.2 * t
            yf = 1.2 - 2.5
            if t > 0:
                chest = float(np.interp(z, tf[:, 0], tf[:, 1])) - .25
                yf = yf * (1 - t) + chest * t
            # The nape rises behind the jaw to meet the base of the skull.
            b += 1.6 * float(smoothstep(chin - 2, chin + 3, z))
            rings.append(ring(0, yf + b, a, b, z, power=2.))
        verts, faces = loft(rings, cap_top=False, cap_bottom=False)
        w = chain_weights(verts, [(Z["neck"] + 1, "body", "neck", 1.), (chin, "neck", "head", 1.)])
        self.mesh.add(verts, faces, w, {"front": fr, "back": back, "side": side, "bias": 1.6, "side_y": 0.},
                      "neck")

    def collar(self, back, side):
        """The kimono neckline: a cone hugging the neck, open down the front in the drawn V."""
        Fh = self.P["head_front"]
        L = self.head_marks()
        # The drawn collar is stretched so its V bottoms out just above the armour's top edge.
        front = Source(Fh, ((L["collar_top"], L["collar_top_row"]), (L["v_z"], L["v_row"])),
                       L["collar_col"], Fh.scale, native=True)
        cy = self.torso_cy
        tf = np.array(self.torso_front)
        table = np.array([(L["v_z"] - 1.6, 6.8, 4.9), (Z["neck"] - .5, 6.0, 4.5), (Z["neck"] + 1.5, 4.8, 4.0),
                          (Z["neck"] + 2.2, 3.6, 3.4), (L["chin"] - 1.2, 3.1, 3.15), (L["chin"] + .3, 2.85, 3.0)])
        z_bot, z_back = table[0, 0], table[-1, 0]
        z_v = L["v_z"]
        v_half = L["v_half"]
        rings = []
        n_up = 22
        for i in range(n_up + 1):
            s = i / n_up
            pts = []
            for t in np.linspace(0, 2 * math.pi, SEG, endpoint=False):
                c, sn = math.cos(t), math.sin(t)
                top = z_back
                if sn < 0:      # front half: the V opens down to z_v at the centre
                    top = min(z_back, z_v + (z_back - z_v) * abs(c) * 4.4 / v_half)
                z = z_bot + (top - z_bot) * s
                a, b = np.interp(z, table[:, 0], table[:, 1]), np.interp(z, table[:, 0], table[:, 2])
                yc = cy + (1.2 - cy) * float(smoothstep(z_bot, z_back, z))
                ex = math.copysign(abs(c) ** (2 / 2.2), c)
                ey = math.copysign(abs(sn) ** (2 / 2.2), sn)
                if sn < 0:      # the lapels lie on the chest, just proud of the throat skin
                    bf = max(b, yc - (float(np.interp(z, tf[:, 0], tf[:, 1])) - .6))
                    pts.append((a * ex, yc + bf * ey, z))
                else:
                    pts.append((a * ex, yc + b * ey, z))
            rings.append(pts)
        verts, faces = loft(rings, cap_top=False, cap_bottom=False)
        w = chain_weights(verts, [(Z["neck"] + 3, "body", "neck", 1.5)])
        Sh = side.part
        side = Source(Sh, ((z_back, L["side_collar_rows"][0]), (z_bot, L["side_collar_rows"][1])),
                      side.col0, side.sx, flip=True, native=True)
        self.mesh.add(verts, faces, w, {"front": front, "back": back, "side": side, "bias": 1.4}, "collar")

    def locks(self, front):
        """The hair and ribbon tails that frame the face, as alpha cards beside it."""
        F = front.part
        alpha = F.pixels[..., 3] > 0
        rows = np.nonzero(alpha.any(1))[0]
        z_top, z_bot = front.z0 + (120 - front.r0) / front.k, front.z0 + (rows.max() + 1 - front.r0) / front.k
        inner = 5.0
        x_left = (0 - front.col0) * front.sx
        x_right = (F.pixels.shape[1] - front.col0) * front.sx
        y = 1.8
        for x0, x1 in ((x_left, -inner), (inner, x_right)):
            nz = 10
            verts, faces = [], []
            for i in range(nz + 1):
                z = z_bot + (z_top - z_bot) * i / nz
                verts += [(x0, y, z), (x1, y, z)]
            for i in range(nz):
                a = 2 * i
                faces.append((a, a + 1, a + 3, a + 2))     # normal -Y: faces the front
            w = [{"head": 1.} for _ in verts]
            self.mesh.add(verts, faces, w, {"front": front, "back": front, "side": front, "card": True}, "locks")

    def ponytail(self, side, back, cut):
        """The hair behind the skull: a side card plus a back card, weighted down the hair bone."""
        alpha = side.alpha
        rows = np.nonzero(alpha.any(1))[0]
        zs = [side.z0 + (r - side.r0) / side.k for r in (rows.min(), rows.max() + 1)]
        z_lo, z_hi = min(zs), max(zs)
        cols = np.nonzero(alpha.any(0))[0]
        y_back = float(np.median(list(cut.values()))) - 3
        ys = [-(c - side.col0) * side.sx for c in (cols.min(), cols.max() + 1)]
        y_far = max(ys)

        def weight(y, z):
            t = float(smoothstep(Z["neck"] + 16, Z["neck"] + 4, z))
            return {"hair": t, "head": 1 - t} if t > 1e-3 else {"head": 1.}

        verts, faces = [], []
        n = 12
        for i in range(n + 1):
            z = z_lo + (z_hi - z_lo) * i / n
            verts += [(0., y_back, z), (0., y_far, z)]
        faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n)]
        self.mesh.add(verts, faces, [weight(y, z) for _, y, z in verts],
                      {"front": side, "back": side, "side": side, "card": True}, "hair")
        # Seen from behind the tail hangs down the back.
        b_rows = np.nonzero(back.alpha.any(1))[0]
        zb_lo = back.z0 + (b_rows.max() + 1 - back.r0) / back.k
        zb_hi = self.head_marks()["eye"] + 4
        xb = [(c - back.col0) * back.sx for c in (0, back.part.pixels.shape[1])]
        yb = max(cut.values()) + .4
        ck = sorted(cut)
        verts = []
        for i in range(n + 1):
            z = zb_lo + (zb_hi - zb_lo) * i / n
            # The top of the card curls into the skull so it has no visible edge.
            t = float(smoothstep(zb_hi - 6, zb_hi, z))
            y = yb * (1 - t) + (float(np.interp(z, ck, [cut[k] for k in ck])) - 1.) * t
            verts += [(-xb[1], y, z), (-xb[0], y, z)]
        faces = [(2 * i + 1, 2 * i, 2 * i + 2, 2 * i + 3) for i in range(n)]
        self.mesh.add(verts, faces, [weight(yb, z) for _, _, z in verts],
                      {"front": back, "back": back, "side": back, "card": True}, "hair")

    # ---------------------------------------------------------------- build
    def build(self):
        Fr = self.P["arm_front_right"]
        a, e, wr, g = Fr.anchor[1], Fr.sockets["elbow"][1], Fr.sockets["wrist"][1], Fr.sockets["grip"][1]
        s = Fr.scale
        self.elbow = Z["shoulder"] - (e - a) * s
        self.wrist = Z["shoulder"] - (wr - a) * s
        self.grip = Z["shoulder"] - (g - a) * s
        self.skeleton()
        self.pelvis()
        self.torso()
        self.head()
        for side in "LR":
            self.leg(side)
            self.foot(side)
            self.arm(side)
        return self


# ---------------------------------------------------------------- texturing
def face_normal(pts):
    pts = np.asarray(pts)
    n = np.zeros(3)
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        n += np.cross(a, b)
    return n / (np.linalg.norm(n) + 1e-9)


def project(sources, p, normal, center):
    """Pick the drawing that faces the same way as this face, return (source, art col, art row)."""
    nx, ny, nz = normal
    if sources.get("foot"):
        return "side", sources["side"].uv(p[1], p[2])
    if abs(nz) > max(abs(nx), abs(ny)) * 1.4:      # caps take the dominant horizontal direction
        d = np.asarray(p) - center
        nx, ny = d[0], d[1]
    if abs(nx) * (1.25 if sources.get("card") else 1 / sources.get("bias", 1.25)) > abs(ny) \
            and p[1] >= sources.get("side_y", -1e9):
        return "side", sources["side"].uv(p[1], p[2])
    if ny < 0:
        return "front", sources["front"].uv(p[0], p[2])
    return "back", sources["back"].uv(p[0], p[2])


def bled(part):
    """Fill transparent pixels with the nearest opaque colour so projected seams never sample holes."""
    px = part.pixels
    mask = (px[..., 3] == 0).astype(np.uint8)
    _, labels = cv2.distanceTransformWithLabels(mask, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(mask == 0)
    lut = np.zeros((labels.max() + 1, 2), int)
    lut[labels[ys, xs]] = np.column_stack((ys, xs))
    src = lut[labels]
    out = px[src[..., 0], src[..., 1]].copy()
    out[..., 3] = 255
    return out


def export(builder):
    m = builder.mesh
    center = {}
    for idx, src, group in m.faces:
        center.setdefault(group, []).extend(m.v[i] for i in idx)
    center = {g: np.mean(v, axis=0) for g, v in center.items()}
    # One atlas tile per drawing used; volumes get bled tiles, the hair card keeps its alpha.
    tiles, corner_uv = {}, []
    for idx, src, group in m.faces:
        pts = [m.v[i] for i in idx]
        # the face center picks the drawing, then every corner is projected with it
        view, _ = project(src, np.mean(pts, axis=0), face_normal(pts), center[group])
        s = src[view]
        card = bool(src.get("card"))
        key = (id(s.part), card)
        if key not in tiles:
            pixels = s.part.pixels if card else bled(s.part)
            if s.native:
                size = pixels.shape[1], pixels.shape[0]
            else:
                scale = abs(s.sx) * DENSITY
                size = (max(1, round(pixels.shape[1] * scale)),
                        max(1, round(pixels.shape[0] * abs(1 / s.k) * DENSITY)))
            tiles[key] = dict(image=Image.fromarray(pixels).resize(size, Image.Resampling.NEAREST),
                              fx=size[0] / pixels.shape[1], fy=size[1] / pixels.shape[0])
        corners = []
        for p in pts:
            h = p[0] if view in ("front", "back") else p[1]
            col, row = s.uv(h, p[2])
            hgt, wid = s.part.pixels.shape[:2]
            corners.append((float(np.clip(col, .5, wid - .5)), float(np.clip(row, .5, hgt - .5))))
        corner_uv.append((key, corners))
    # shelf-pack the tiles
    width, pad, x, y, row_h = 2048, 4, 0, 0, 0
    rects = {}
    for key, t in sorted(tiles.items(), key=lambda kv: -kv[1]["image"].height):
        w, h = t["image"].size
        if x + w + pad > width:
            x, y, row_h = 0, y + row_h + pad, 0
        rects[key] = (x + pad, y + pad)
        x, row_h = x + w + pad, max(row_h, h)
    height = 1 << math.ceil(math.log2(y + row_h + 2 * pad))
    atlas = Image.new("RGBA", (width, height))
    for key, (px, py) in rects.items():
        atlas.alpha_composite(tiles[key]["image"], (px, py))
    uvs = []
    for key, corners in corner_uv:
        t, (px, py) = tiles[key], rects[key]
        uvs.append([((px + c * t["fx"]) / width, 1 - (py + r * t["fy"]) / height) for c, r in corners])
    data = dict(
        key=builder.key, world=WORLD,
        verts=[[round(c, 4) for c in v] for v in m.v],
        faces=[f[0] for f in m.faces], uvs=[[[round(u, 6), round(v, 6)] for u, v in f] for f in uvs],
        cards=[bool(f[1].get("card")) for f in m.faces],
        weights=[{k: round(v, 4) for k, v in w.items()} for w in m.weights],
        bones={k: dict(head=list(map(float, h)), tail=list(map(float, t)), parent=p)
               for k, (h, t, p) in builder.bones.items()},
        weapon=weapon(builder),
    )
    OUT.mkdir(parents=True, exist_ok=True)
    atlas.save(OUT / f"{builder.key}.png")
    (OUT / f"{builder.key}.json").write_text(json.dumps(data), encoding="utf-8")
    return data, atlas


def weapon(builder):
    """The yari as its own swappable card pair, held at item_R's grip."""
    W = builder.P["weapon"]
    out = OUT / f"{builder.key}_weapon.png"
    OUT.mkdir(parents=True, exist_ok=True)
    s = W.scale
    size = (max(1, round(W.pixels.shape[1] * s * DENSITY)), round(W.pixels.shape[0] * s * DENSITY))
    Image.fromarray(W.pixels).resize(size, Image.Resampling.NEAREST).save(out)
    h, w = W.pixels.shape[:2]
    return dict(image=out.name, top=W.anchor[1] * s, bottom=(h - W.anchor[1]) * s, half=w * s / 2,
                u0=(W.anchor[0]) / w)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys", nargs="+")
    args = parser.parse_args()
    for key in args.keys:
        data, atlas = export(Builder(key).build())
        print(f"{key}: {len(data['verts'])} verts, {len(data['faces'])} faces, {len(data['bones'])} bones, "
              f"atlas {atlas.size}")


if __name__ == "__main__":
    main()
