"""Build Kitsuki Gendo's head: a modelled face, layered hair clumps and wire spectacles, with painted 4096 atlases.

    python tools/build_gendo_head.py OUT_FOLDER        # writes NAME.mdl/.pm and tex/*.png there (no Blender, no engine)
    python tools/build_gendo_head.py --install         # the same into native_human, with a variant for every hat

Everything is authored in model units with x forward, y up and +z on his right, after the dialogue portrait
bust/gendo/neutral.png; the engine's +z is his left, so build() mirrors the finished parts. The eyes sit at y 108, the nose tip at x 10.2 and the neck on the shared body's neck, as on his
former head, so that masks, hats and the glasses fidget keep their places.
"""
import re
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import human_fit as h
import human_fit_repair as repair

NAME = "trav_gendo_modelled_portrait_face"
TEMPLATE = "native_human/trav_gendo_portrait_face"      # his former head: file layout and materials
SKIN = np.array((209., 181., 159.))                     # the skin of the body (trav_gendo.pm, basecol a5785a)
SHADE = np.array((160., 113., 95.))
INK = (30, 34, 36)
AXIS = 1.0                                              # x of the vertical axis through skull and neck
SIZE = 4096


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(x, middle, width):
    return np.exp(-((x - middle) / width) ** 2)


# ---------------------------------------------------------------------------------------------------------------- face

#         y      front  side  back   roundness of the cross-section (2 = ellipse, less = more pointed)
SKULL = np.array((
    (96.7,   1.6,  .30,  .6, 1.9),
    (99.6,   2.0,  .40,  .3, 1.9),
    (100.2,  3.6,  .75, -.2, 1.85),
    (100.55, 5.3, 1.25, -.7, 1.8),
    (100.85, 7.0, 1.70, -1.2, 1.8),
    (101.1,  8.05, 1.95, -1.6, 1.75),
    (101.4,  8.6, 2.3, -2.1, 1.7),
    (101.9,  8.88, 2.75, -2.6, 1.7),
    (102.6,  8.92, 3.35, -3.3, 1.72),
    (103.4,  8.97, 4.05, -4.1, 1.78),
    (104.4,  9.0, 4.78, -4.9, 1.88),
    (105.4,  8.95, 5.35, -5.5, 2.0),
    (106.5,  8.85, 5.77, -6.0, 2.1),
    (107.7,  8.80, 5.98, -6.3, 2.15),
    (109.0,  9.0, 6.08, -6.4, 2.15),
    (110.0,  9.05, 6.10, -6.4, 2.15)))
CROWN = 6.3
FINE = np.linspace(SKULL[0, 0], 110, 1200)


def curve(x, y):
    """A smooth line through the points that never overshoots them (monotone cubic)."""
    d = np.diff(y) / np.diff(x)
    m = np.concatenate((d[:1], np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / np.where(d[1:] + d[:-1] == 0, 1, d[1:] + d[:-1]), 0), (0,)))
    i = np.clip(np.searchsorted(x, FINE, "right") - 1, 0, len(d) - 1)
    w = x[i + 1] - x[i]
    t = (FINE - x[i]) / w
    return ((1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * w * m[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * w * m[i + 1])


SMOOTH = [curve(SKULL[:, 0], SKULL[:, i]) for i in range(1, 5)]


def table(y):
    y = np.asarray(y, float)
    out = [np.interp(np.minimum(y, 110), FINE, line) for line in SMOOTH]
    c = np.sqrt(np.clip(1 - (np.clip(y - 110, 0, CROWN) / CROWN) ** 2, 1e-5, 1))
    front, side, back, power = out
    return AXIS + (front - AXIS) * c, side * c, AXIS + (back - AXIS) * c, power


def skull(theta, y):
    """Radius of the head and neck around the axis."""
    front, side, back, power = table(y)
    c, s = np.cos(theta), np.sin(theta)
    reach = np.where(c > 0, front - AXIS, AXIS - back)
    head = (np.abs(c / np.maximum(reach, .01)) ** power + np.abs(s / np.maximum(side, .01)) ** power) ** (-1 / power)
    wide = 3.05 + .22 * smooth(101.5, 99.3, y)           # just outside the body's own neck, which ends at 99.2
    neck = 1 / np.sqrt((c / (wide - .06 * (c > 0))) ** 2 + (s / wide) ** 2)
    neck = neck * np.where(y > 106, .2, 1 - .8 * smooth(103.5, 106, y))
    k = .55                                             # a smooth union of the two
    d = np.clip(.5 + .5 * (head - neck) / k, 0, 1)
    return neck * (1 - d) + head * d + k * d * (1 - d)


def features(z, y):
    """How far the face stands forward of the plain skull."""
    u = np.abs(z)
    nose = .62 * bump(z, 0, .62) * smooth(108.6, 105.6, y) * smooth(104.5, 104.95, y)
    nose += .72 * bump(z, 0, .60) * bump(y, 105.15, .62) * smooth(104.5, 104.95, y)
    nose += .16 * bump(u, .55, .32) * bump(y, 104.95, .35)
    socket = -.32 * bump(u, 2.75, 1.45) * bump(y, 107.75, .95)
    lid = .10 * bump(u, 2.75, 1.2) * bump(y, 107.75, .75)
    brow = .14 * bump(u, 2.6, 1.9) * bump(y, 109.3, .7)
    lips = (.12 * bump(y, 103.75, .22) + .14 * bump(y, 103.2, .24) - .10 * bump(y, 103.47, .10)) * bump(z, 0, 1.0)
    chin = .14 * bump(y, 101.9, .5) * bump(z, 0, 1.1) - .12 * bump(y, 102.6, .35) * bump(z, 0, 1.3)
    cheek = .12 * bump(u, 3.6, 1.4) * bump(y, 105.6, 1.1)
    return nose + socket + lid + brow + lips + chin + cheek


ROWS = np.concatenate((np.linspace(96.8, 99.6, 6)[:-1], np.linspace(99.6, 101.5, 22)[:-1], np.linspace(101.5, 111.5, 70)[:-1],
                       110 + CROWN * np.sin(np.linspace(np.arcsin(1.5 / CROWN), np.pi / 2, 18))))
FACE_V = .70                                            # share of the atlas height that belongs to the skin
BEND = 1.35


def face_point(t, y):
    theta = np.sign(t) * np.pi * np.abs(t) ** BEND
    r = skull(theta, y)
    x, z = AXIS + r * np.cos(theta), r * np.sin(theta)
    return np.stack((x + features(z, y) * smooth(.1, .6, np.cos(theta)), np.broadcast_to(y, x.shape), z), -1)


def grid_faces(rows, columns, flip=False):
    a = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    quads = np.stack((a, a + 1, a + columns + 1, a + columns), 1)
    if flip:
        quads = quads[:, ::-1]
    return np.concatenate((quads[:, :3], quads[:, (0, 2, 3)]))


class Part:
    """Points, atlas coordinates and triangles gathered for one material."""

    def __init__(self):
        self.p, self.uv, self.n, self.f, self.tag, self.count = [], [], [], [], [], 0

    def add(self, p, uv, f, normals=None, tag=0):
        p = np.asarray(p, float).reshape(-1, 3)
        n = vertex_normals(p, f) if normals is None else normals
        self.p.append(p)
        self.uv.append(np.asarray(uv, float).reshape(-1, 2))
        self.n.append(n)
        self.f.append(f + self.count)
        self.tag.append(np.full(len(p), tag))
        self.count += len(p)

    def join(self):
        return [np.concatenate(v) for v in (self.p, self.uv, self.n, self.f, self.tag)]


def vertex_normals(p, f):
    n = np.zeros_like(p)
    c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    for i in range(3):
        np.add.at(n, f[:, i], c)
    _, same = np.unique(np.round(p, 4), axis=0, return_inverse=True)        # one normal per place
    same = same.ravel()
    whole = np.zeros((same.max() + 1, 3))
    np.add.at(whole, same, n)
    n = whole[same]
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)


def outward(p, f, middle):
    """Turn the triangles so that they face away from the middle."""
    c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    return f if ((p[f].mean(1) - middle) * c).sum() > 0 else f[:, ::-1]


def add_face(part):
    t = np.linspace(-1, 1, 133)
    p = face_point(t[None, :], ROWS[:, None])
    v = np.linspace(FACE_V, 0, len(ROWS))
    uv = np.stack(np.broadcast_arrays((t[None, :] + 1) / 2, v[:, None]), -1)
    p = p.reshape(-1, 3)
    part.add(p, uv, outward(p, grid_faces(len(ROWS), len(t)), (AXIS, 108, 0)))


EAR_BOX = (.02, .73, .22, .93)                          # atlas place of the ears (u0, v0, u1, v1)
METAL_BOX = (.26, .74, .60, .80)


def ear_shape(rho, phi):
    """Ear seen from the side: forward, up and thickness for a ring rho (0 middle .. 1 rim) and an angle."""
    c, s = np.cos(phi), np.sin(phi)
    wide = 1.12 + .24 * s - .10 * np.maximum(-s, 0)
    a = rho * wide * c * (1 - .10 * np.maximum(-s, 0)) - .10 * s
    b = rho * 1.95 * s
    front = smooth(.2, .9, c)                           # no rim where the ear grows out of the cheek
    rise = .10 + .34 * bump(rho, .86, .13) * (1 - .8 * front) - .22 * bump(rho, .25, .32) + .16 * bump(rho, .56, .10) * (1 - front)
    return a, b, rise * smooth(1.06, .97, rho)


def add_ears(part):
    rho, phi = np.linspace(.001, 1, 15), np.linspace(0, 2 * np.pi, 37)
    R, F = np.meshgrid(rho, phi, indexing="ij")
    a, b, rise = ear_shape(R, F)
    turn = np.radians(36)
    for side in (1, -1):
        for back in (False, True):
            out = rise if not back else -.34 * smooth(1.0, .75, R)
            x = AXIS - 1.0 + a * np.cos(turn) + out * np.sin(turn) * .6
            z = 6.0 - a * np.sin(turn) + out * np.cos(turn)
            p = np.stack((x + .10 * b, 106.25 + b, side * z), -1).reshape(-1, 3)
            u0, v0, u1, v1 = EAR_BOX
            uv = np.stack((u0 + (u1 - u0) * (.5 + .40 * a / 1.36), v0 + (v1 - v0) * (.5 - .45 * b / 1.95)), -1)
            if back:
                uv = np.full(uv.shape, (.5 * (u0 + u1), v1 - .006))
            f = grid_faces(len(rho), len(phi))
            n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]).sum(0)[2] * side
            part.add(p, uv, f if (n > 0) != back else f[:, ::-1])


# ---------------------------------------------------------------------------------------------------------- spectacles

EYE = (2.72, 107.72)                                    # z and y of the middle of an eye
RING = (2.86, 107.35, 2.05)                             # z, y and radius of a lens
LENS_X, LENS_TURN = 9.98, np.radians(17)


def tube(part, path, radius, closed=False, sides=8):
    path = np.asarray(path, float)
    n = len(path)
    ahead = np.roll(path, -1, 0) - np.roll(path, 1, 0) if closed else np.gradient(path, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    up = np.tile((1., 0, 0), (n, 1))
    up[np.abs(ahead[:, 0]) > .8] = (0, 1., 0)
    a = np.cross(ahead, up)
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(a, ahead)
    turn = np.linspace(0, 2 * np.pi, sides + 1)
    radius = np.broadcast_to(radius, n)[:, None, None]
    p = path[:, None] + radius * (np.cos(turn)[None, :, None] * a[:, None] + np.sin(turn)[None, :, None] * b[:, None])
    if closed:
        p = np.concatenate((p, p[:1]))
    u0, v0, u1, v1 = METAL_BOX
    uv = np.stack(np.broadcast_arrays(np.linspace(u0, u1, len(p))[:, None], (v0 + (v1 - v0) * turn / (2 * np.pi))[None]), -1)
    p = p.reshape(-1, 3)
    f = grid_faces(len(p) // (sides + 1), sides + 1)
    centre = np.repeat(path if not closed else np.concatenate((path, path[:1])), sides + 1, 0)
    c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    if (c * (p[f].mean(1) - centre[f].mean(1))).sum() < 0:
        f = f[:, ::-1]
    part.add(p, uv, f, tag=1)


def on_lens(side, across, up):
    """A point in the plane of one lens; across runs outward from the lens middle."""
    return np.stack((LENS_X - across * np.sin(LENS_TURN) - .0 * up, RING[1] + up, side * (RING[0] + across * np.cos(LENS_TURN))), -1)


def bezier(points, n):
    points, t = np.asarray(points, float), np.linspace(0, 1, n)[:, None]
    while len(points.shape) == 2:
        points = points[None].repeat(n, 0)
    while points.shape[1] > 1:
        points = points[:, :-1] * (1 - t[:, None]) + points[:, 1:] * t[:, None]
    return points[:, 0]


def add_glasses(part):
    turn = np.linspace(0, 2 * np.pi, 73)[:-1]
    for side in (1, -1):
        tube(part, on_lens(side, RING[2] * np.cos(turn), RING[2] * np.sin(turn)), .10, closed=True)
        a = np.radians(14)
        hinge = on_lens(side, np.array(RING[2] * np.cos(a) + .02), np.array(RING[2] * np.sin(a)))
        corner = hinge + (-.35, .02, side * .42)
        ear = np.array((.9, 108.12, side * 6.28))
        tube(part, np.concatenate((bezier((hinge, hinge + (.02, 0, side * .32), corner), 8),
                                   bezier((corner, corner + (-3.2, .05, side * .45), ear + (1.5, 0, 0), ear), 18)[1:],
                                   bezier((ear, ear + (-.9, -.05, 0), ear + (-1.35, -.9, -side * .1), ear + (-1.4, -1.7, -side * .25)), 9)[1:])), .09)
        tube(part, hinge + np.array(((0., -.17, 0), (0, .17, 0))) + (.05, 0, side * .06), .12, sides=8)     # hinge
    a = np.radians(24)
    ends = [on_lens(s, np.array(-RING[2] * np.cos(a)), np.array(RING[2] * np.sin(a))) for s in (1, -1)]
    tube(part, bezier((ends[0], ends[0] + (.45, .55, -.2), ends[1] + (.45, .55, .2), ends[1]), 17), .10)


# ---------------------------------------------------------------------------------------------------------------- hair

MIDDLE = np.array((AXIS, 109.8, 0.))
WHORL = np.array((-.4, 117.9, -1.5))


def shell(d):
    """Distance from MIDDLE to the lie of the hair in a direction (unit vectors)."""
    a = np.where(d[..., 0] > 0, 9.15, 8.35)
    b = np.where(d[..., 1] > 0, 8.0, 10.6)
    c = np.where(d[..., 2] > 0, 6.95, 7.05)
    return 1 / np.sqrt((d[..., 0] / a) ** 2 + (d[..., 1] / b) ** 2 + (d[..., 2] / c) ** 2)


def lie(x=None, y=None, z=None, off=0., back=False):
    """The point of the hair's lie with the given two coordinates (front or +z side unless back)."""
    if x is None:
        d = np.array(((9.15 if not back else 8.35), (8.0 if y > MIDDLE[1] else 10.6), 6.95))
        rest = max(1 - ((y - MIDDLE[1]) / d[1]) ** 2 - (z / d[2]) ** 2, .02)
        p = np.array((AXIS + (-1 if back else 1) * d[0] * rest ** .5, y, z))
    else:
        d = np.array(((9.15 if x > AXIS else 8.35), (8.0 if y > MIDDLE[1] else 10.6), 6.95))
        rest = max(1 - ((y - MIDDLE[1]) / d[1]) ** 2 - ((x - AXIS) / d[0]) ** 2, .02)
        p = np.array((x, y, (-1 if back else 1) * d[2] * rest ** .5))
    v = p - MIDDLE
    return p + v / np.linalg.norm(v) * off


STRIPS = 12                                             # painted locks side by side in the hair atlas
TONE = {"light": (0, 1, 2, 3), "plain": (4, 5, 6), "mid": (7, 8, 9), "dark": (10,), "under": (11,)}


def spline(points, n):
    points = np.asarray(points, float)
    ends = np.vstack((2 * points[0] - points[1], points, 2 * points[-1] - points[-2]))
    step = np.concatenate(((0,), np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))))
    out = []
    for s in np.linspace(0, step[-1], n):
        i = min(np.searchsorted(step, s, "right") - 1, len(points) - 2)
        t = (s - step[i]) / (step[i + 1] - step[i])
        a, b, c, d = ends[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


class Hair:
    def __init__(self, seed=7):
        self.part, self.dice, self.locks = Part(), np.random.default_rng(seed), 0

    def lock(self, points, wide, thick, tone="plain", rows=23, taper=1.2, root=.5, waist=.55, tag=0, bare=False, blade=None):
        """One tapered lock along points (world space). Its body follows the lie of the hair, its tip is free."""
        path = spline(points, rows)
        for _ in range(5):
            path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
        t = np.linspace(0, 1, rows)
        ahead = np.gradient(path, axis=0)
        ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
        up = (path - MIDDLE) / np.array((9., 9., 7.)) ** 2 * 60
        up /= np.linalg.norm(up, axis=1, keepdims=True)
        free = np.zeros((rows, 1))
        if blade is not None:                           # the free end turns its flat side this way
            free = smooth(.42, .85, t)[:, None]
            up = up * (1 - free) + np.asarray(blade, float) * free
        up -= (up * ahead).sum(1, keepdims=True) * ahead
        up /= np.linalg.norm(up, axis=1, keepdims=True)
        side = np.cross(ahead, up)
        w = wide * (root + (1 - root) * smooth(0, .34, t)) * (1 - np.clip((t - waist) / (1 - waist), 0, 1) ** taper)
        w = np.maximum(w, .004)
        high = thick * (.35 + .65 * smooth(0, .3, t)) * np.minimum(1, (w / wide) ** .7 + .02)
        n = 9
        u = np.linspace(-1, 1, n)
        flat = path[:, None] + side[:, None] * (w[:, None] * u)[..., None]
        if bare:
            body = flat
            lift = np.broadcast_to(up[:, None], flat.shape)
        else:                                           # wrap the width round the head
            d = path - MIDDLE
            off = np.linalg.norm(d, axis=1) - shell(d / np.linalg.norm(d, axis=1, keepdims=True))
            q = flat - MIDDLE
            q /= np.linalg.norm(q, axis=2, keepdims=True)
            body = MIDDLE + q * (shell(q) + off[:, None])[..., None]
            lift = q * (1 - free[:, None]) + up[:, None] * free[:, None]
            lift /= np.linalg.norm(lift, axis=2, keepdims=True)
            body = body * (1 - free[:, None]) + flat * free[:, None]
        ridge = (1 - u ** 2) ** .75 + .14 * np.cos(u * 9.2) * (1 - u ** 2)
        top = body + lift * (high[:, None] * ridge)[..., None]
        low = body[:, ::2] - lift[:, ::2] * ((high * (.22 + .5 * free[:, 0]))[:, None] * (1 - u[::2] ** 2))[..., None]
        strip = TONE[tone][self.locks % len(TONE[tone])]
        self.locks += 1
        if tone == "light":                             # the green light lies on one height all round the crown
            rise = np.degrees(np.arcsin(np.clip((path[:, 1] - MIDDLE[1]) / np.linalg.norm(path - MIDDLE, axis=1), -1, 1)))
            v = np.clip(.40 + (37 - rise) / 95 + self.dice.uniform(-.03, .03), .005, .995)
            v = np.maximum.accumulate(v)
        else:
            v = .005 + .99 * t
        across = .5 + .455 * u * (1 if self.dice.random() < .5 else -1)
        uv = np.stack(np.broadcast_arrays((strip + across)[None] / STRIPS, v[:, None]), -1)
        p = top.reshape(-1, 3)
        f = grid_faces(rows, n)
        c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        if (c * lift.reshape(-1, 3)[f[:, 0]]).sum() < 0:
            f = f[:, ::-1]
        own = vertex_normals(p, f)
        calm = own * .62 + lift.reshape(-1, 3) * .38      # a softer light across neighbouring locks
        calm /= np.linalg.norm(calm, axis=1, keepdims=True)
        self.part.add(p, uv, f, calm, tag)
        p = low.reshape(-1, 3)
        m = low.shape[1]
        f = grid_faces(rows, m)
        c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        if (c * lift[:, ::2].reshape(-1, 3)[f[:, 0]]).sum() > 0:
            f = f[:, ::-1]
        under = (TONE["under"][0] + .5 + .4 * u[::2]) / STRIPS
        self.part.add(p, np.stack(np.broadcast_arrays(under[None], v[:, None]), -1), f, tag=tag)

    def fall(self, tip, bend, wide, thick=.55, off=.25, tone="light", start=None, side=0., strands=1, flick=None, **more):
        """A lock from the whorl over the head to a tip. bend: how far (0..1) down the way the middle point lies."""
        tip = np.asarray(tip, float)
        root = np.asarray(WHORL if start is None else start, float)
        aim = tip if flick is None else np.asarray(flick, float)
        a, b = root - MIDDLE, aim - MIDDLE
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        across = np.cross(a, b)
        across /= np.linalg.norm(across) + 1e-9
        points = [MIDDLE + a * (shell(a) - .30)]
        for s in (.12, .32, .55, bend):
            d = a * np.sin((1 - s) * np.arccos(np.clip(a @ b, -1, 1))) + b * np.sin(s * np.arccos(np.clip(a @ b, -1, 1)))
            d = d / np.linalg.norm(d) + across * side * np.sin(np.pi * s)
            d /= np.linalg.norm(d)
            points.append(MIDDLE + d * (shell(d) + off * (.6 + .4 * s) + .30 * np.sin(np.pi * min(s * 1.5, 1)) - .25 * (s < .2)))
        if flick is not None:
            points.append(np.asarray(flick, float))
        points.append(tip)
        self.lock(points, wide, thick, tone, **more)
        for _ in range(strands):                        # thin strands that break the edge of the broad lock
            shift = self.dice.choice((-1, 1)) * self.dice.uniform(.35, .8) * wide
            along = np.cross(b, points[-1] - points[-2])
            along /= np.linalg.norm(along) + 1e-9
            moved = [p + along * shift * k for p, k in zip(points, np.linspace(.5, 1.25, len(points)))]
            moved = [p + (p - MIDDLE) / np.linalg.norm(p - MIDDLE) * (.12 + thick * .45) for p in moved]
            moved[-1] = moved[-1] + (points[-1] - points[-2]) * self.dice.uniform(-.45, .10)
            self.lock(moved, wide * self.dice.uniform(.34, .48), thick * .55, tone, rows=21, **more)


def make_hair():
    hair = Hair()
    L = lie
    # A dark cap under the locks, so that no skin shows between them.
    theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 73), np.linspace(0, 1, 26))
    turn = np.abs(np.degrees(theta))
    edge = np.interp(turn, (0, 38, 60, 82, 100, 122, 180), (113.3, 113.1, 111.5, 109.9, 107.0, 103.3, 102.3))
    y = edge + (117.795 - edge) * np.sin(rise * np.pi / 2)
    tall = np.where(y > MIDDLE[1], 8.0, 10.6)
    ring = np.sqrt(np.clip(1 - ((y - MIDDLE[1]) / tall) ** 2, 0, 1))
    c, s = np.cos(theta), np.sin(theta)
    out = np.maximum(ring / np.sqrt((c / np.where(c > 0, 9.15, 8.35)) ** 2 + (s / 7.0) ** 2) - .22, 0)
    out = np.minimum(out, skull(theta, np.minimum(y, 116)) + .12 + 2.6 * smooth(0, .35, rise))
    p = np.stack((AXIS + out * c, y, out * s), -1).reshape(-1, 3)
    uv = np.stack(((TONE["dark"][0] + .5 + .35 * np.sin(theta * 3)) / STRIPS, .1 + .8 * (1 - rise)), -1)
    hair.part.add(p, uv, outward(p, grid_faces(26, 73), MIDDLE))

    # Nape: short pointed locks under everything, the tips turned out, no two alike.
    nape = ((-4.9, 103.3, 1.0), (-4.0, 101.9, .9), (-2.9, 102.6, .95), (-1.8, 101.4, 1.05), (-.6, 102.3, .9), (.5, 101.2, 1.05),
            (1.7, 102.4, .95), (2.7, 101.5, 1.0), (3.8, 102.7, .9), (4.7, 102.1, .95))
    for i, (z, y, wide) in enumerate(nape):
        out = .8 + .35 * (i % 3)
        hair.lock((L(y=109.0, z=z * 1.1, back=True), L(y=105.4, z=z, back=True, off=.2), L(y=y + 1.4, z=z * .96, back=True, off=.25),
                   L(y=y, z=z * 1.10, back=True, off=out)), wide, .5, "mid", rows=20, root=.7)
    # Lower layer of the back, then the broad upper one.
    low = ((-5.6, 104.6, 1.25), (-4.0, 103.8, 1.3), (-2.3, 104.9, 1.35), (-.6, 103.6, 1.35), (1.1, 104.8, 1.35), (2.7, 103.8, 1.3), (4.4, 104.7, 1.25))
    for i, (z, y, wide) in enumerate(low):
        hair.fall(L(y=y, z=z * 1.06, back=True, off=1.35 - .3 * (i % 2)), .70, wide, .6, off=.32, tone="mid", side=.05 * (1 if z > 0 else -1), strands=1,
                  start=WHORL + (-1.3, -.3, z * .15))
    high = ((-5.9, 107.0, 1.5), (-4.3, 106.2, 1.55), (-2.5, 107.4, 1.6), (-.7, 106.0, 1.6), (1.2, 107.2, 1.6), (3.0, 106.1, 1.55), (4.7, 107.3, 1.5), (6.0, 106.4, 1.3))
    for i, (z, y, wide) in enumerate(high):
        hair.fall(L(y=y, z=z * 1.05, back=True, off=1.5 - .35 * (i % 2)), .70, wide, .7, off=.62 + .16 * (i % 2), tone="light" if i in (2, 5) else "plain",
                  side=.07 * (1 if z > 0 else -1), strands=1, start=WHORL + (-.8, -.1, z * .14))

    # His right side (+z). Behind the ear the hair flicks out in a wing of falling steps.
    wing = (((-1.7, 110.6, 11.0), (-.6, 109.9, 8.0), 1.55, "plain"), ((-2.6, 108.7, 9.9), (-1.7, 108.3, 7.7), 1.45, "plain"),
            ((-3.2, 106.7, 8.9), (-2.6, 106.6, 7.0), 1.25, "plain"), ((-3.4, 104.7, 7.7), (-3.0, 105.0, 6.2), 1.1, "mid"),
            ((-3.3, 102.9, 6.4), (-3.2, 103.7, 5.3), .95, "mid"))
    for tip, knee, wide, tone in wing:
        hair.fall(tip, .66, wide, .8, off=.42, tone=tone, flick=knee, side=-.05, strands=1, blade=(.93, .3, .1), taper=1.1, waist=.55)
    hair.fall((1.4, 109.0, 7.75), .72, 1.5, .55, off=.40, tone="plain", side=.02, strands=1)                    # over the ear
    hair.fall((2.9, 107.4, 7.1), .72, 1.6, .55, off=.60, tone="light", side=.03, strands=1)
    hair.fall((3.3, 105.6, 6.35), .72, 1.35, .5, off=.22, tone="plain", side=.03, strands=0)                      # before the ear
    hair.fall((4.7, 104.5, 5.6), .72, 1.35, .5, off=.45, tone="light", side=.05, strands=1)

    # His left side (-z): the hair covers the ear and ends in outturned points at the jaw.
    for tip, wide, off, tone in (((4.4, 103.9, -6.0), 1.4, .45, "light"), ((3.6, 106.4, -6.9), 1.5, .25, "plain"), ((2.7, 102.5, -7.2), 1.3, .35, "plain"), ((.6, 103.6, -8.2), 1.3, .55, "plain"),
                                 ((-1.3, 102.2, -7.8), 1.25, .35, "mid"), ((-3.0, 103.5, -7.9), 1.2, .5, "plain"), ((-3.6, 101.9, -6.1), 1.0, .3, "mid"),
                                 ((1.7, 106.3, -8.7), 1.5, .85, "light"), ((-1.2, 105.6, -9.0), 1.5, .85, "plain")):
        hair.fall(tip, .70, wide, .65, off=off, tone=tone, side=.03, strands=1)

    # Fringe, from his right to his left: broad wedges that hang free in front of the forehead.
    fringe = ((5.45, 106.9, 1.45, .10, "plain"), (4.35, 108.2, 1.45, .12, "light"), (3.1, 108.9, 1.4, .11, "light"), (1.75, 109.2, 1.35, .10, "light"),
              (-1.7, 109.3, 1.35, .0, "plain"), (-2.95, 108.8, 1.4, -.03, "plain"), (-4.15, 108.0, 1.4, -.05, "plain"), (-5.2, 106.3, 1.5, -.05, "plain"))
    for i, (z, y, wide, side, tone) in enumerate(fringe):
        hair.fall(L(y=y, z=z, off=.35), .74, wide, .50, off=.26 + .16 * (i % 2), tone=tone, side=side, strands=1, taper=1.05)
    hair.fall(L(y=107.7, z=.05, off=.05), .74, 1.6, .42, off=.36, tone="light", side=.04, strands=0, taper=1.05)

    # The antenna: one curl that springs from the whorl and hangs over to his left.
    root = WHORL + (.3, -.3, 0)
    curl = (root, root + (.2, 1.3, -.8), root + (.5, 2.5, -2.7), root + (.8, 2.4, -5.1), root + (1.0, .7, -7.2), root + (1.0, -2.6, -8.35))
    hair.lock(curl, .66, .30, "plain", rows=36, root=.5, waist=.38, taper=1.15, tag=9, bare=True, blade=(.9, .5, 0))
    return hair


# ------------------------------------------------------------------------------------------------------------- painting

class Canvas:
    """The face seen from the front: z and y in model units, drawn large and scaled down."""
    SCALE, LEFT, TOP, WIDE, HIGH = 440, -7.0, 112.6, 14.0, 13.0

    def __init__(self):
        shape = int(self.HIGH * self.SCALE), int(self.WIDE * self.SCALE), 3
        self.image = np.empty(shape, np.float32)
        self.image[:] = SKIN

    def dots(self, points):
        points = np.asarray(points, float)
        return np.stack(((points[:, 0] - self.LEFT), (self.TOP - points[:, 1])), 1) * self.SCALE

    def mask(self, *shapes, soft=0.):
        m = np.zeros(self.image.shape[:2], np.uint8)
        for points in shapes:
            cv2.fillPoly(m, [np.round(self.dots(points) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        m = m.astype(np.float32) / 255
        if soft:
            m = cv2.GaussianBlur(m, (0, 0), soft * self.SCALE)
        return m

    def paint(self, mask, color, strength=1.):
        self.image += (mask * strength)[..., None] * (np.asarray(color, np.float32) - self.image)

    def fill(self, points, color, soft=0., strength=1., inside=None):
        m = self.mask(points, soft=soft)
        self.paint(m if inside is None else m * inside, color, strength)

    def stroke(self, points, widths, color, strength=1., inside=None):
        points = np.asarray(points, float)
        if len(points) < 12:
            points = bezier(points, 40)
        along = np.gradient(points, axis=0)
        side = np.stack((-along[:, 1], along[:, 0]), 1) / (np.linalg.norm(along, axis=1, keepdims=True) + 1e-9)
        t = np.linspace(0, 1, len(points))
        w = np.interp(t, np.linspace(0, 1, len(widths)), widths)[:, None] / 2
        self.fill(np.concatenate((points + side * w, (points - side * w)[::-1])), color, 0, strength, inside)


def oval(z, y, a, b, n=80):
    t = np.linspace(0, 2 * np.pi, n)
    return np.stack((z + a * np.cos(t), y + b * np.sin(t)), 1)


def paint_eye(c, s):
    """One eye; s = +1 his right. Local coordinates run outward from the nose, so both eyes match."""
    ez, ey = EYE
    at = lambda points: np.stack((s * (ez + np.asarray(points, float)[:, 0]), ey + np.asarray(points, float)[:, 1]), 1)
    upper = bezier(((-1.42, -.20), (-.95, .40), (.35, .76), (1.58, .46)), 50)
    lower = bezier(((1.55, .42), (1.18, -.62), (-.35, -1.12), (-1.42, -.18)), 50)
    white = c.mask(at(np.concatenate((upper, lower))))
    c.fill(at(np.concatenate((upper, lower)) * (1.10, 1.25)), SHADE, .10, .45)             # the hollow of the eye
    c.paint(white, (238, 241, 238))
    c.fill(at(np.concatenate((upper, upper[::-1] - (0, .34)))), (168, 178, 184), .02, .9, white)
    iz, iy, ia, ib = .02, .02, .80, .86                                                    # iris
    iris = c.mask(at(oval(iz, iy, ia, ib))) * white
    c.paint(iris, (20, 62, 34))
    inner = c.mask(at(oval(iz, iy, ia * .87, ib * .87))) * white
    c.paint(inner, (56, 158, 62))
    c.paint(c.mask(at(oval(iz, iy + .62, .80, .52)), soft=.05) * inner, (24, 84, 42), .92)
    c.paint(c.mask(at(oval(iz, iy - .46, .48, .30)), soft=.05) * inner, (150, 226, 92), .95)
    c.paint(c.mask(at(oval(iz, iy, .33, .40))) * white, (10, 30, 22))
    c.paint(c.mask(oval(s * ez + iz * s + .27, ey + .30, .19, .22)) * white, (252, 255, 250))       # the light falls from one side
    c.paint(c.mask(oval(s * ez + iz * s - .28, ey - .36, .09, .10)) * white, (225, 250, 215))
    # Lids: a heavy flat upper lash line with a wing, and a light lower one.
    lash = np.concatenate((bezier(((-1.50, -.30), (-1.0, .36), (.35, .80), (1.65, .48)), 40),
                           bezier(((1.65, .48), (1.88, .32), (2.05, .24)), 10)[1:]))
    c.stroke(at(lash), (.07, .22, .30, .33, .36, .28, .02), INK)
    c.stroke(at(((1.42, .20), (1.70, .10), (1.86, -.08))), (.14, .10, .01), INK)
    c.stroke(at(((1.50, .30), (1.15, -.62), (-.05, -1.00), (-.75, -.72))), (.13, .09, .06, .01), (70, 48, 44))
    c.stroke(at(((-1.18, .42), (-.6, .98), (.5, 1.22), (1.50, .88))), (.02, .07, .07, .02), (120, 78, 66))
    c.stroke(at(((-.75, -1.30), (-.05, -1.50), (.65, -1.30))), (.01, .055, .01), (164, 116, 98))    # tired line below


def paint_face():
    c = Canvas()
    # Soft colour: a little warmth on cheeks and nose, and the shadow of the fringe.
    for s in (1, -1):
        c.fill(oval(s * 3.5, 105.3, 1.1, .55), (216, 160, 140), .35, .38)
    c.fill(oval(0, 105.2, .6, .35), (216, 160, 140), .22, .30)
    z = np.linspace(-7, 7, 200)
    shadow = 109.75 + .28 * np.abs(((z * .78 + .3) % 1) - .5) * 2 - .035 * z * z
    c.fill(np.concatenate((np.stack((z, shadow), 1), ((7, 113), (-7, 113)))), SHADE, .02, .62)
    for s in (1, -1):
        paint_eye(c, s)
        # Brows drawn down towards the nose; his right one is raised: he does not believe you.
        lift = .20 if s > 0 else 0.
        brow = np.array(((.62, 109.02), (1.7, 109.62), (3.2, 110.12), (4.75, 109.55)))
        brow[:, 1] += lift * np.array((.2, .8, 1.2, 1.0))
        c.stroke(brow * (s, 1), (.20, .40, .40, .27, .02), INK)
        if s > 0:
            c.stroke(np.array(((.50, 109.25), (.62, 108.9), (.52, 108.5))), (.01, .06, .01), (150, 102, 86))
    # Nose: one small shadow at its side and the line under the tip.
    c.fill(bezier(((-.02, 104.72), (-.62, 104.70), (-.70, 105.25), (-.20, 105.75), (-.30, 105.1), (-.02, 104.72)), 40), SHADE, .02, .75)
    c.stroke(np.array(((.30, 104.70), (.10, 104.55), (-.18, 104.60), (-.42, 104.80))), (.01, .10, .10, .01), (96, 58, 50))
    # Mouth: closed, straight, the corners a little down.
    c.stroke(np.array(((1.02, 103.34), (.5, 103.60), (-.5, 103.60), (-1.02, 103.34))), (.06, .12, .10, .12, .05), (88, 44, 42))
    c.stroke(np.array(((.36, 102.86), (0, 102.78), (-.36, 102.86))), (.01, .07, .01), (166, 118, 100))
    return c


def paint_skin():
    """The face atlas: the front drawing projected on the modelled face, plain skin round it, ears and metal below."""
    c = paint_face()
    sheet = np.empty((SIZE, SIZE, 3), np.float32)
    sheet[:] = SKIN
    high = int(SIZE * FACE_V) + 24
    v = (np.arange(high) + .5) / SIZE / FACE_V
    y = np.interp(v, np.linspace(0, 1, len(ROWS)), ROWS[::-1])
    t = (np.arange(SIZE) + .5) / SIZE * 2 - 1
    theta = np.sign(t) * np.pi * np.abs(t) ** BEND
    z = np.empty((high, SIZE), np.float32)
    for a in range(0, high, 256):
        z[a:a + 256] = skull(theta[None], y[a:a + 256, None]) * np.sin(theta)[None]
    small = cv2.resize(c.image, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    k = c.SCALE / 2
    Y = np.broadcast_to(y[:, None], z.shape).astype(np.float32)
    drawn = cv2.remap(small, (z - c.LEFT) * k - .5, (c.TOP - Y) * k - .5, cv2.INTER_AREA if False else cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_REPLICATE)
    front = smooth(.15, .32, np.cos(theta))[None, :, None] * smooth(100.6, 101.4, Y)[..., None]
    skin = SKIN + (drawn - SKIN) * front
    # The jaw's soft shadow on the throat, gone before the collar, and hair colour on the scalp.
    turn = np.abs(np.degrees(theta))[None]
    under = smooth(101.35, 100.7, Y) * smooth(98.4, 100.4, Y) * smooth(120, 60, turn)
    skin = skin + (under * .34)[..., None] * (SHADE - skin)
    edge = np.interp(turn, (0, 38, 60, 82, 100, 122, 180), (113.2, 113.0, 111.4, 109.8, 107.2, 103.7, 102.8))
    skin = skin + smooth(edge - .06, edge + .06, Y)[..., None] * (np.array((24, 31, 33)) - skin)
    sheet[:high] = skin
    # Ears.
    u0, v0, u1, v1 = [int(x * SIZE) for x in EAR_BOX]
    w, q = u1 - u0, v1 - v0
    gx, gy = np.meshgrid((np.arange(w) + .5) / w, (np.arange(q) + .5) / q)
    a, b = (gx - .5) / .40 * 1.36, (.5 - gy) / .45 * 1.95
    wide = 1.12 + .12 * b
    rho = np.hypot((a + .05 * b) / wide, b / 1.95)
    ear = np.empty((q, w, 3), np.float32)
    ear[:] = SKIN
    hollow = smooth(.70, .62, rho) * smooth(-.95, -.55, b)
    ear += (hollow * .85)[..., None] * (SHADE - ear)
    ridge = bump(np.hypot((a - .10) / .62, (b - .05) / 1.12), .72, .10) * (b > -.7)
    ear += (ridge * .75)[..., None] * (SKIN - ear)
    line = bump(rho, .69, .028) * smooth(.75, .2, a / wide)
    ear += (line * .75)[..., None] * (np.array((104, 64, 56)) - ear)
    sheet[v0:v1, u0:u1] = ear
    # Metal: a pale wire between two dark edges, as the portraits draw it.
    u0, v0, u1, v1 = [int(x * SIZE) for x in METAL_BOX]
    turn = (np.arange(v1 - v0) + .5) / (v1 - v0) * 2 * np.pi
    light = np.clip(.5 + .5 * np.cos(2 * turn), 0, 1)[:, None, None] ** 2
    pad = 30
    metal = np.array((50, 52, 56)) * (1 - light) + np.array((168, 172, 172)) * light
    sheet[v0 - pad:v1 + pad, u0 - pad:u1 + pad] = np.pad(metal, ((pad, pad), (0, 0), (0, 0)), "wrap")
    return np.clip(sheet, 0, 255).astype(np.uint8)


def paint_hair():
    """Twelve locks side by side: four with the green light, three plain, three for the lower layers, scalp, underside."""
    dice = np.random.default_rng(21)
    wide = SIZE / STRIPS
    sheet = np.empty((SIZE, SIZE, 3), np.float32)
    v = (np.arange(SIZE) + .5) / SIZE
    for strip in range(STRIPS):
        kind = next(k for k, group in TONE.items() if strip in group)
        x0, x1 = int(round(strip * wide)), int(round((strip + 1) * wide))
        u = (np.arange(x1 - x0) + .5) / (x1 - x0)
        U, V = np.meshgrid(u, v)
        # (2026-12-23) half as light again and greener: the game's own light made him look black-haired
        base = {"light": (66, 106, 94), "plain": (62, 99, 88), "mid": (52, 83, 75), "dark": (32, 50, 47), "under": (20, 30, 29)}[kind]
        lock = np.empty((*U.shape, 3), np.float32)
        lock[:] = base
        body = 1 - .30 * smooth(.30, .0, V) + .06 * np.sin(U * 9 + strip)
        body *= 1 - .16 * smooth(.35, .95, np.abs(U * 2 - 1))
        lock *= body[..., None]
        if kind not in ("dark", "under"):
            for _ in range(4):                          # broad paler and darker strands
                m, w = dice.uniform(.12, .88), dice.uniform(.05, .12)
                sway = m + .03 * np.sin(V * dice.uniform(2, 5) + dice.uniform(0, 6))
                lock *= (1 + dice.choice((.16, .12, -.20)) * bump(U, sway, w) * smooth(0, .2, V))[..., None]
            for _ in range(5):                          # drawn lines, thick to thin
                m, a = dice.uniform(.10, .90), dice.uniform(0, .55)
                b = a + dice.uniform(.25, .60)
                sway = m + (.5 - m) * .35 * smooth(.5, 1, V) + .02 * np.sin(V * dice.uniform(2, 6) + dice.uniform(0, 6))
                w = dice.uniform(.005, .013) * np.clip(np.minimum((V - a) / .08, (b - V) / .2), 0, 1)
                line = np.clip((w - np.abs(U - sway)) / .003 + .5, 0, 1) * (w > 0)
                lock += (line * .85)[..., None] * (np.array((9, 15, 17)) - lock)
        if kind == "light":
            middle = .40 + dice.uniform(-.008, .008)
            green = np.zeros_like(U)
            left = dice.uniform(.12, .30)
            stop = left + dice.uniform(.45, .60)
            while left < stop:                           # facets with hollow ends, slivers between them
                w = dice.choice((.34, .05, .26, .30))
                right = min(left + w, .90)
                s = np.clip((U - left) / max(right - left, .01), 0, 1)
                bow = 4 * s * (1 - s)
                tall = dice.uniform(.036, .056) if w > .1 else dice.uniform(.018, .034)
                shift = dice.uniform(-.008, .008)
                inside = (U > left) & (U < right)
                green = np.maximum(green, inside * np.clip((tall * (1 - .42 * bow) - np.abs(V - middle - shift - .012 * bow)) / .0012 + .5, 0, 1))
                left = right + dice.uniform(.018, .06)
            lock += (green * .88)[..., None] * (np.array((134, 200, 112)) - lock)
        if kind != "under":
            rim = smooth(.93, .985, np.abs(U * 2 - 1))
            lock += (rim * .85)[..., None] * (np.array((9, 15, 17)) - lock)
        sheet[:, x0:x1] = lock
    return np.clip(sheet, 0, 255).astype(np.uint8)


# -------------------------------------------------------------------------------------------------------------- export

def save(folder, name, parts, textures, like=None):
    """Write NAME.mdl and NAME.pm: slot 0 face, ears and spectacles, slot 1 hair."""
    model, _ = h.mesh(TEMPLATE)
    joined = [p.join() for p in parts]
    count = len(joined[0][0])
    p, uv, n = [np.concatenate((joined[0][i], joined[1][i])) for i in range(3)]
    # The throat bends with the body's neck: the same share of the neck bone at each height.
    bend = np.interp(joined[0][0][:, 1], (96.7, 97.75, 98.75, 99.25, 101), (.75, .58, .34, .24, 0))
    neck = np.concatenate((bend * (joined[0][4] == 0), np.zeros(len(joined[1][0]))))
    low = np.round(neck * 255).astype(int)
    bones = np.zeros((len(p), 4), int)
    bones[:, 0], bones[:, 1] = model.bones.index("head"), model.bones.index("neck")
    weight = np.zeros((len(p), 4), int)
    weight[:, 0], weight[:, 1] = 255 - low, low
    streams = {h.POSITION: p, h.NORMAL: np.clip(np.round(n * 32767), -32767, 32767), h.UV: uv, h.WIDX: bones, h.WEIGHT: weight}
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.mdl").write_bytes(repair.write(model, streams, [joined[0][3], joined[1][3] + count]))
    text = h.read(f"resource/{TEMPLATE}.pm").decode("utf8").replace("\r", "")
    text = re.sub(r'modeldata = "[^"]+"', f'modeldata = "{name}.mdl"', text)
    head, first, second = re.split(r"(?=\{\n\t\tname)", text)
    first = re.sub(r'texture0 = .*', f'texture0 = "tex/{textures[0]}"', first)
    first = re.sub(r'texture1 = .*', 'texture1 = null', first)
    second = re.sub(r'texture0 = .*', f'texture0 = "tex/{textures[1]}"', second).replace("regenerated_neck_blend", "hair")
    second = re.sub(r"basecol = 0x\w+", "basecol = 0xffffffff", second)
    (folder / f"{name}.pm").write_bytes((head + first + second).encode())
    return len(joined[0][3]), len(joined[1][3])


def build():
    face = Part()
    add_face(face)
    add_ears(face)
    add_glasses(face)
    parts = face, make_hair().part
    for part in parts:
        part.p = [p * (1, 1, -1) for p in part.p]
        part.n = [n * (1, 1, -1) for n in part.n]
        part.f = [f[:, ::-1] for f in part.f]
    return parts


def pressed(parts, hat, helmet):
    """The same head under a hat: hair that would come through the hat is drawn in, and the antenna is tucked away."""
    model, _ = h.mesh(hat)
    turns, rises = 90, 45
    middle = MIDDLE
    tri = model.points[np.vstack(model.faces).astype(int)]
    room = np.full((turns, rises), np.inf)
    n = 9
    for i in range(n + 1):
        for j in range(n + 1 - i):
            q = tri[:, 0] + (tri[:, 1] - tri[:, 0]) * i / n + (tri[:, 2] - tri[:, 0]) * j / n
            q = q[(q[:, 1] > 110.5) | (helmet & (q[:, 0] < -1.5))] - middle     # not the ties and tassels
            far = np.linalg.norm(q, axis=1)
            a = ((np.arctan2(q[:, 2], q[:, 0]) / (2 * np.pi) + 1) % 1 * turns).astype(int) % turns
            e = np.clip(((np.arcsin(q[:, 1] / far) / np.pi + .5) * rises).astype(int), 0, rises - 1)
            np.minimum.at(room, (a, e), far)
    wide = room.copy()
    for da in (-1, 0, 1):
        wide = np.minimum(wide, np.roll(room, da, 0))
    room = np.minimum(wide, np.minimum(np.concatenate((wide[:, 1:], wide[:, -1:]), 1), np.concatenate((wide[:, :1], wide[:, :-1]), 1)))
    out = []
    for part in parts:
        p, uv, normal, f, tag = part.join()
        q = p - middle
        far = np.linalg.norm(q, axis=1)
        a = ((np.arctan2(q[:, 2], q[:, 0]) / (2 * np.pi) + 1) % 1 * turns).astype(int) % turns
        e = np.clip(((np.arcsin(q[:, 1] / np.maximum(far, 1e-6)) / np.pi + .5) * rises).astype(int), 0, rises - 1)
        limit = np.minimum(room[a, e], 99) - .25
        soft = np.maximum(limit - .9, 1)
        # the locks keep their order while they are squeezed into the last bit of room
        new = np.where(far > soft, soft + .9 * (1 - np.exp(-(far - soft) / .9)), far)
        new = np.where(tag != 1, new, far)
        fresh = Part()
        fresh.add(middle + q * (new / np.maximum(far, 1e-6))[:, None], uv, f[~(tag[f] == 9).any(1)], normal, 0)
        fresh.tag = [tag]
        out.append(fresh)
    return out


HATS = ("A102", "A103", "A110", "A113", "A160", "A170", "A171")
BANDS = ("A143", "A172")


def install():
    """The head, its variants and the index entries. Changes only the lines about him."""
    import json

    import human_fit_hats as hats
    human, tailoring = h.PROJECT / "resource/native_human", h.PROJECT / "resource/native_tailoring"
    face, hair = build()
    names = [f"{NAME}_{k}_srgb.png" for k in ("skin", "hair")]
    print("triangles: face and glasses %d, hair %d" % save(human, NAME, (face, hair), names))
    (human / "tex").mkdir(exist_ok=True)
    for name, sheet in zip(names, (paint_skin(), paint_hair())):
        cv2.imwrite(str(human / "tex" / name), sheet[..., ::-1], (cv2.IMWRITE_PNG_COMPRESSION, 9))
    path = human / "index.json"
    text = path.read_bytes().decode()
    old = json.loads(text)["trav_gendo"]["face"]
    if old != NAME:
        assert text.count(f'"{old}"') == 1
        path.write_bytes(text.replace(f'"{old}"', f'"{NAME}"').encode())
    path = tailoring / "index.json"
    text = path.read_bytes().decode()
    index = json.loads(text)
    fits = index["headFits"]
    for kind in HATS:
        record = fits[f"trav_gendo:{kind}"]
        variant = f"{NAME}_{kind.lower()}"
        save(human, variant, pressed((face, hair), "native_tailoring/" + record["mesh"], kind in hats.HELMET), names)
        record["face"] = variant
    for kind in BANDS:                                  # the closed rings were made for his former, smooth hair
        fits.pop(f"trav_gendo:{kind}", None)
    h.table.cache_clear()
    h.mesh.cache_clear()
    m = hats.measure(NAME)
    print({k: round(float(v), 2) for k, v in m.items()})
    fit = hats.fits(m)
    seat = {}
    for kind in BANDS:
        source = f"native_tailoring/trav_gendo_{kind}_approved_brow"
        seat[kind] = hats.write_model("native_tailoring", h.read(f"resource/{source}.pm"), f"{NAME.replace('_portrait_face', '')}_{kind}_wrap",
                                      hats.wrap(NAME, m, kind, fit[kind], source))
    seat["mask"] = hats.mask_fit(NAME)
    seat.update({item: hats.eye_mask_fit(NAME, item) for item in hats.HOLES})
    index["hatFits"].pop(old, None)
    index["hatFits"][NAME] = seat
    compact = lambda value: json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    for key in ("headFits", "hatFits"):
        text = hats.put(text, key, index[key], compact)
    path.write_bytes(text.encode())


def main():
    if "--install" in sys.argv:
        return install()
    out = Path(sys.argv[1])
    face, hair = build()
    names = [f"{NAME}_{k}_srgb.png" for k in ("skin", "hair")]
    print("triangles: face and glasses %d, hair %d" % save(out, NAME, (face, hair), names))
    (out / "tex").mkdir(exist_ok=True)
    if "--mesh" not in sys.argv:
        for name, sheet in zip(names, (paint_skin(), paint_hair())):
            cv2.imwrite(str(out / "tex" / name), sheet[..., ::-1], (cv2.IMWRITE_PNG_COMPRESSION, 9))


if __name__ == "__main__":
    main()
