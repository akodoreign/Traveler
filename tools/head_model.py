"""The workshop for the travelers' modelled heads: a face, layered hair clumps and painted 4096 atlases, no AI and no Blender.

Each traveler has a file of their own (tools/head_rensei.py ...; Gendo, the first, is build_gendo_head.py) that describes one
person in a class made from Head: skull, features, eyes, brows, hairline, hair, ornaments, colours. Nothing here is a face by itself.

Everything is authored in model units with x forward, y up and +z on the person's RIGHT; the engine's +z is their left, so
Head.build() mirrors the finished parts. Person files are run like this:

    python tools/head_rensei.py OUT_FOLDER [--mesh | --draft]   # NAME.mdl/.pm and tex/*.png (without / with small ones)
    python tools/head_rensei.py --install             # into native_human, with a variant for every hat, and the index entries

The game's light darkens a lot: judge colours there, not in a renderer.
"""
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import human_fit as h
import human_fit_repair as repair

TEMPLATE = "native_human/trav_gendo_portrait_face"      # a packed head with two materials: file layout only
AXIS = 1.0                                              # x of the vertical axis through skull and neck
DRAFT = "--draft" in sys.argv                           # small quick pictures while working on a head
SIZE = 1024 if DRAFT else 4096


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def skin_of(basecol):
    """The painted colour that equals a body's basecol (native_human/KEY.pm), which the game takes as linear light."""
    return np.array([(int(basecol[i:i + 2], 16) / 255) ** (1 / 2.2) * 255 for i in (0, 2, 4)])


def bump(x, middle, width):
    return np.exp(-((x - middle) / width) ** 2)


# ------------------------------------------------------------------------------------------------------------- geometry

def grid_faces(rows, columns, flip=False):
    a = (np.arange(rows - 1)[:, None] * columns + np.arange(columns - 1)).ravel()
    quads = np.stack((a, a + 1, a + columns + 1, a + columns), 1)
    if flip:
        quads = quads[:, ::-1]
    return np.concatenate((quads[:, :3], quads[:, (0, 2, 3)]))


class Part:
    """Points, atlas coordinates and triangles gathered for one material. Tags: 1 hard (metal, ties), 9 left out under hats."""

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


def bezier(points, n):
    points, t = np.asarray(points, float), np.linspace(0, 1, n)[:, None]
    while len(points.shape) == 2:
        points = points[None].repeat(n, 0)
    while points.shape[1] > 1:
        points = points[:, :-1] * (1 - t[:, None]) + points[:, 1:] * t[:, None]
    return points[:, 0]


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


def tube(part, path, radius, box, closed=False, sides=8, tag=1):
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
    u0, v0, u1, v1 = box
    uv = np.stack(np.broadcast_arrays(np.linspace(u0, u1, len(p))[:, None], (v0 + (v1 - v0) * turn / (2 * np.pi))[None]), -1)
    p = p.reshape(-1, 3)
    f = grid_faces(len(p) // (sides + 1), sides + 1)
    centre = np.repeat(path if not closed else np.concatenate((path, path[:1])), sides + 1, 0)
    c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    if (c * (p[f].mean(1) - centre[f].mean(1))).sum() < 0:
        f = f[:, ::-1]
    part.add(p, uv, f, tag=tag)


def ribbon(part, path, across, wide, thick, box, closed=False, tag=1, curl=.12):
    """A flat cloth strip along path. across: the direction of its width at each point (or one for all)."""
    path = np.asarray(path, float)
    n = len(path)
    ahead = np.roll(path, -1, 0) - np.roll(path, 1, 0) if closed else np.gradient(path, axis=0)
    ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
    across = np.broadcast_to(np.asarray(across, float), (n, 3)).copy()
    across -= (across * ahead).sum(1, keepdims=True) * ahead
    across /= np.linalg.norm(across, axis=1, keepdims=True)
    out = np.cross(ahead, across)
    wide, thick = np.broadcast_to(wide, n), np.broadcast_to(thick, n)
    # cross-section: a pillow with soft edges, front then back
    u = np.concatenate((np.linspace(-1, 1, 9), np.linspace(1, -1, 9)))
    s = np.concatenate((np.ones(9), -np.ones(9))) * np.concatenate((np.sqrt(1 - np.linspace(-1, 1, 9) ** 2), np.sqrt(1 - np.linspace(1, -1, 9) ** 2)))
    p = path[:, None] + (across[:, None] * (u[None] * wide[:, None] / 2)[..., None]
                         + out[:, None] * (s[None] * thick[:, None] / 2 + curl * thick[:, None] * u[None] ** 2)[..., None])
    if closed:
        p = np.concatenate((p, p[:1]))
    u0, v0, u1, v1 = box
    uv = np.stack(np.broadcast_arrays(np.linspace(u0, u1, len(p))[:, None], (v0 + (v1 - v0) * (.5 + .47 * u))[None]), -1)
    p = p.reshape(-1, 3)
    f = grid_faces(len(p) // 18, 18)
    centre = np.repeat(path if not closed else np.concatenate((path, path[:1])), 18, 0)
    c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
    if (c * (p[f].mean(1) - centre[f].mean(1))).sum() < 0:
        f = f[:, ::-1]
    part.add(p, uv, f, tag=tag)


def ball(part, middle, radii, box, turn=np.eye(3), tag=1, rows=11, columns=17):
    """A knot: an ellipsoid turned by a matrix."""
    a, b = np.meshgrid(np.linspace(0, np.pi, rows), np.linspace(0, 2 * np.pi, columns), indexing="ij")
    d = np.stack((np.sin(a) * np.cos(b), np.cos(a), np.sin(a) * np.sin(b)), -1).reshape(-1, 3)
    p = np.asarray(middle, float) + (d * radii) @ np.asarray(turn, float).T
    u0, v0, u1, v1 = box
    uv = np.stack((u0 + (u1 - u0) * b / (2 * np.pi), v0 + (v1 - v0) * a / np.pi), -1)
    part.add(p, uv, outward(p, grid_faces(rows, columns), np.asarray(middle, float)), tag=tag)


# ---------------------------------------------------------------------------------------------------------------- hair

class Lie:
    """How the hair lies round the head: an ellipsoid about MIDDLE. radii: front, back, top, low, right (+z), left."""
    hanging = False

    def __init__(self, middle, front, back, top, low, right, left):
        self.middle = np.array(middle, float)
        self.radii = front, back, top, low, right, left

    def centre(self, p):
        return self.middle

    def reach(self, d, y=None):
        """Distance from the centre to the lie of the hair in a direction (unit vectors)."""
        front, back, top, low, right, left = self.radii
        a = np.where(d[..., 0] > 0, front, back)
        b = np.where(d[..., 1] > 0, top, low)
        c = np.where(d[..., 2] > 0, right, left)
        return 1 / np.sqrt((d[..., 0] / a) ** 2 + (d[..., 1] / b) ** 2 + (d[..., 2] / c) ** 2)

    def rise(self, p):
        """Height on the head as an angle in degrees: 90 at the crown, 0 at the middle."""
        return np.degrees(np.arcsin(np.clip((p[:, 1] - self.middle[1]) / np.linalg.norm(p - self.middle, axis=1), -1, 1)))

    def out(self, p):
        """The point's distance vector from the centre."""
        return p - self.centre(p)

    def on(self, turn, y, off=0.):
        """The point of the lie at a turn (degrees from the front, + = their right) and a height."""
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        front, back, top, low, right, left = self.radii
        ring = np.sqrt(max(1 - ((y - self.middle[1]) / (top if y > self.middle[1] else low)) ** 2, .0004))
        r = ring / np.sqrt((c / (front if c > 0 else back)) ** 2 + (s / (right if s > 0 else left)) ** 2)
        p = np.array((self.middle[0] + r * c, y, self.middle[2] + r * s))
        v = self.out(p)
        return p + v / np.linalg.norm(v) * off


class Hang(Lie):
    """Hair that lies on the crown and hangs straight down below the middle of the head.

    fall: rows of (y, front, side, back) factors on the radii below the middle, for hair that swings in or out."""
    hanging = True

    def __init__(self, middle, front, back, top, right, left, fall=((0, 1, 1, 1),)):
        super().__init__(middle, front, back, top, 1., right, left)
        self.table = np.array(sorted(fall), float)

    def centre(self, p):
        c = np.broadcast_to(self.middle, p.shape).copy()
        c[..., 1] = np.maximum(np.minimum(p[..., 1], self.middle[1]), -1e9)
        return c

    def factors(self, y):
        rows = np.vstack((self.table[self.table[:, 0] < self.middle[1]], (self.middle[1], 1, 1, 1)))
        return [np.interp(np.minimum(y, self.middle[1]), rows[:, 0], rows[:, i]) for i in (1, 2, 3)]

    def reach(self, d, y=None):
        front, back, top, _, right, left = self.radii
        f, s, b = self.factors(np.full(d.shape[:-1], self.middle[1]) if y is None else y)
        a = np.where(d[..., 0] > 0, front * f, back * b)
        c = np.where(d[..., 2] > 0, right, left) * s
        up = np.maximum(d[..., 1], 0)
        return 1 / np.sqrt((d[..., 0] / a) ** 2 + (up / top) ** 2 + (d[..., 2] / c) ** 2)

    def rise(self, p):
        return np.where(p[:, 1] > self.middle[1], super().rise(p), np.degrees((p[:, 1] - self.middle[1]) / 8.))

    def on(self, turn, y, off=0.):
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        flat = np.array((c, 0., s))
        ring = np.sqrt(max(1 - ((y - self.middle[1]) / self.radii[2]) ** 2, .0004)) if y > self.middle[1] else 1.
        r = ring * float(self.reach(flat, np.float64(y)))
        p = np.array((self.middle[0] + r * c, y, self.middle[2] + r * s))
        v = self.out(p)
        return p + v / np.linalg.norm(v) * off


STRIPS = 12                                             # painted locks side by side in the hair atlas


class Hair:
    """Gathers locks. tones: {name: strips of the atlas}; the tones in shine carry the light at one height all round the head."""

    def __init__(self, lie, whorl, tones, seed=7, shine=("light",)):
        self.part, self.dice, self.locks = Part(), np.random.default_rng(seed), 0
        self.lie, self.whorl, self.tones, self.shine = lie, np.array(whorl, float), tones, shine

    def lock(self, points, wide, thick, tone="plain", rows=23, taper=1.2, root=.5, waist=.55, tag=0, bare=False, blade=None,
             body=None, shine=None, blunt=0., calm=.38):
        """One tapered lock along points (world space). Its body follows the lie of the hair, its tip is free.

        body: another centre for a lock that belongs to a tail or knot (its outside faces away from there).
        blunt: how wide the end stays (cut hair), 0 = a point."""
        lie = self.lie
        path = spline(points, rows)
        for _ in range(5):
            path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
        t = np.linspace(0, 1, rows)
        ahead = np.gradient(path, axis=0)
        ahead /= np.linalg.norm(ahead, axis=1, keepdims=True)
        if body is None:
            up = lie.out(path) / np.array((9., 9., 7.)) ** 2 * 60
        else:
            up = path - np.asarray(body, float)
        up /= np.linalg.norm(up, axis=1, keepdims=True)
        free = np.zeros((rows, 1))
        if blade is not None:                           # the free end turns its flat side this way
            free = smooth(.42, .85, t)[:, None]
            up = up * (1 - free) + np.asarray(blade, float) * free
        up -= (up * ahead).sum(1, keepdims=True) * ahead
        up /= np.linalg.norm(up, axis=1, keepdims=True)
        side = np.cross(ahead, up)
        w = wide * (root + (1 - root) * smooth(0, .34, t)) * (1 - (1 - blunt) * np.clip((t - waist) / (1 - waist), 0, 1) ** taper)
        w = np.maximum(w, .004)
        high = thick * (.35 + .65 * smooth(0, .3, t)) * np.minimum(1, (w / wide) ** .7 + .02)
        if blunt:
            high = high * np.sqrt(np.clip((1 - t) / .06, .02, 1))
        n = 9
        u = np.linspace(-1, 1, n)
        flat = path[:, None] + side[:, None] * (w[:, None] * u)[..., None]
        if bare or body is not None:
            base = flat
            lift = np.broadcast_to(up[:, None], flat.shape)
        else:                                           # wrap the width round the head
            d = lie.out(path)
            off = np.linalg.norm(d, axis=1) - lie.reach(d / np.linalg.norm(d, axis=1, keepdims=True), path[:, 1])
            middle = lie.centre(flat)
            q = flat - middle
            q /= np.linalg.norm(q, axis=2, keepdims=True)
            base = middle + q * (lie.reach(q, flat[..., 1]) + off[:, None])[..., None]
            lift = q * (1 - free[:, None]) + up[:, None] * free[:, None]
            lift /= np.linalg.norm(lift, axis=2, keepdims=True)
            base = base * (1 - free[:, None]) + flat * free[:, None]
        ridge = (1 - u ** 2) ** .75 + .14 * np.cos(u * 9.2) * (1 - u ** 2)
        top = base + lift * (high[:, None] * ridge)[..., None]
        low = base[:, ::2] - lift[:, ::2] * ((high * (.22 + .5 * free[:, 0]))[:, None] * (1 - u[::2] ** 2))[..., None]
        strip = self.tones[tone][self.locks % len(self.tones[tone])]
        self.locks += 1
        if (tone in self.shine) if shine is None else shine:      # the light lies on one height all round the crown
            rise = lie.rise(path)
            v = .40 + (37 - rise) / 95 + self.dice.uniform(-.03, .03)
            if lie.hanging and rise[-1] < -18:          # a long lock: what is left of the picture is spread down to its tip
                shift = v[0] - .40 - (37 - rise[0]) / 95
                v = np.where(rise > 37, v, .40 + shift + (.59 - shift) * (37 - rise) / (37 - rise[-1]))
            v = np.clip(v, .005, .995)
            if abs(rise[0] - rise[-1]) < 30:                      # a lock that runs along the head shows its picture from end to end
                v = .005 + .99 * t
            elif rise[-1] > rise[0]:                              # combed up
                v = np.minimum.accumulate(v)
            else:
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
        soft = own * (1 - calm) + lift.reshape(-1, 3) * calm      # a softer light across neighbouring locks
        soft /= np.linalg.norm(soft, axis=1, keepdims=True)
        self.part.add(p, uv, f, soft, tag)
        p = low.reshape(-1, 3)
        m = low.shape[1]
        f = grid_faces(rows, m)
        c = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]])
        if (c * lift[:, ::2].reshape(-1, 3)[f[:, 0]]).sum() > 0:
            f = f[:, ::-1]
        under = (self.tones["under"][0] + .5 + .4 * u[::2]) / STRIPS
        self.part.add(p, np.stack(np.broadcast_arrays(under[None], v[:, None]), -1), f, tag=tag)

    def fall(self, tip, bend, wide, thick=.55, off=.25, tone="light", start=None, side=0., strands=1, flick=None, steps=(.12, .32, .55), **more):
        """A lock from the whorl over the head to a tip. bend: how far (0..1) down the way the middle point lies."""
        lie = self.lie
        middle = lie.middle
        tip = np.asarray(tip, float)
        root = np.asarray(self.whorl if start is None else start, float)
        aim = tip if flick is None else np.asarray(flick, float)
        drop = max(middle[1] - aim[1], 0) if lie.hanging else 0
        a, b = root - middle, aim - middle
        if drop:                                        # down the head to its middle, then straight down
            b[1] = 0
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        across = np.cross(a, b)
        across /= np.linalg.norm(across) + 1e-9
        turn = np.arccos(np.clip(a @ b, -1, 1))
        arc = turn * 8.
        points = [middle + a * (lie.reach(a) - .30)]
        for s in (*steps, bend):
            here, down = (s, 0.) if not drop else (min(s * (arc + drop) / arc, 1), max(s * (arc + drop) - arc, 0))
            d = a * np.sin((1 - here) * turn) + b * np.sin(here * turn)
            d = d / np.linalg.norm(d) + across * side * np.sin(np.pi * s)
            d /= np.linalg.norm(d)
            if drop and here == 1:
                d[1] = 0
                d /= np.linalg.norm(d)
            far = lie.reach(d, np.float64(middle[1] - down)) if drop else lie.reach(d)
            points.append(middle - (0, down, 0) + d * (far + off * (.6 + .4 * s) + .30 * np.sin(np.pi * min(s * 1.5, 1)) - .25 * (s < .2)))
        if flick is not None:
            points.append(np.asarray(flick, float))
        points.append(tip)
        self.lock(points, wide, thick, tone, **more)
        for _ in range(strands):                        # thin strands that break the edge of the broad lock
            shift = self.dice.choice((-1, 1)) * self.dice.uniform(.35, .8) * wide
            along = np.cross(b, points[-1] - points[-2])
            along /= np.linalg.norm(along) + 1e-9
            moved = [p + along * shift * k for p, k in zip(points, np.linspace(.5, 1.25, len(points)))]
            moved = [p + lie.out(p) / np.linalg.norm(lie.out(p)) * (.12 + thick * .45) for p in moved]
            moved[-1] = moved[-1] + (points[-1] - points[-2]) * self.dice.uniform(-.45, .10)
            self.lock(moved, wide * self.dice.uniform(.34, .48), thick * .55, tone, **{"rows": 21, **more, "blunt": 0.})

    def sweep(self, way, wide, thick=.55, tone="plain", strands=0, end=None, **more):
        """A lock along places on the head: (turn from the front, height, off the lie). end: a last point in the open air."""
        lie = self.lie
        points = [lie.on(*w) for w in way] + ([] if end is None else [np.asarray(end, float)])
        self.lock(points, wide, thick, tone, **more)
        for _ in range(strands):
            shift = self.dice.choice((-1, 1)) * self.dice.uniform(.35, .8) * wide
            ahead = np.gradient(np.array(points), axis=0)
            moved = []
            for p, a, k in zip(points, ahead, np.linspace(.4, 1.25, len(points))):
                out = lie.out(p) / np.linalg.norm(lie.out(p))
                side = np.cross(out, a)
                moved.append(p + side / (np.linalg.norm(side) + 1e-9) * shift * k + out * (.12 + thick * .45))
            moved[-1] = moved[-1] + (points[-1] - points[-2]) * self.dice.uniform(-.40, .08)
            self.lock(moved, wide * self.dice.uniform(.30, .46), thick * .55, tone, **{**more, "blunt": 0., "root": .06})

    def comb(self, line, knot, rise, tones=lambda i, row, turn: "light" if (i + row) % 2 == 0 else "plain" if abs(turn) < 100 else "mid",
             layers=((14, 0.), (22, 2.6)), nape=.5, **more):
        """Everything combed up tight to a knot: roots along the hairline (line: its height at a turn), in layers (step, how much higher)."""
        lie, knot, rise = self.lie, np.asarray(knot, float), np.asarray(rise, float)
        for row, (step, high) in enumerate(layers):
            for i, turn in enumerate(np.arange(-180 + row * 9, 180, step)):
                y = line(turn) - .10 + high
                if abs(turn) > 112 and not row:
                    y += nape
                a = lie.on(turn, min(y, 116.0), .05)
                far = knot + np.array((np.cos(np.radians(turn)), 0, np.sin(np.radians(turn)))) * .8 + rise * .1
                way = [a]
                for s in (.3, .62):
                    d = lie.middle + (a - lie.middle) * (1 - s) + (far - lie.middle) * s
                    v = d - lie.middle
                    if v[1] < 0:
                        v[1] *= .4
                    e = v / np.linalg.norm(v)
                    way.append(lie.middle + e * (lie.reach(e) + .10 + row * .14))
                self.lock((*way, far), **{**dict(wide=1.5, thick=.24, tone=tones(i, row, turn), rows=24, root=.10 if abs(turn) < 112 else .4, waist=.8, taper=1.5), **more})

    def cap(self, head, top, sink=.22, tone="dark", rows=26, side=None):
        """A dark cap under the locks, so that no skin shows between them. Its edge is the head's hairline."""
        lie = self.lie
        middle = lie.middle
        front, back, high, low, right, left = lie.radii
        theta, rise = np.meshgrid(np.linspace(-np.pi, np.pi, 73), np.linspace(0, 1, rows))
        edge = head.hairline(np.degrees(theta))
        y = edge + (top - edge) * np.sin(rise * np.pi / 2)
        c, s = np.cos(theta), np.sin(theta)
        if lie.hanging:
            ring = np.sqrt(np.clip(1 - (np.maximum(y - middle[1], 0) / high) ** 2, 0, 1))
            f, g, b = lie.factors(y)
        else:
            ring = np.sqrt(np.clip(1 - ((y - middle[1]) / np.where(y > middle[1], high, low)) ** 2, 0, 1))
            f = g = b = 1.
        out = np.maximum(ring / np.sqrt((c / np.where(c > 0, front * f, back * b)) ** 2 + (s / ((side or max(right, left)) * g)) ** 2) - sink, 0)
        out = np.minimum(out, head.skull(theta, np.minimum(y, 116)) + .12 + 2.6 * smooth(0, .35, rise))
        p = np.stack((AXIS + out * c, y, out * s), -1).reshape(-1, 3)
        uv = np.stack(((self.tones[tone][0] + .5 + .35 * np.sin(theta * 3)) / STRIPS, .1 + .8 * (1 - rise)), -1)
        self.part.add(p, uv, outward(p, grid_faces(rows, 73), middle))


# ------------------------------------------------------------------------------------------------------------- painting

def oval(z, y, a, b, n=80):
    t = np.linspace(0, 2 * np.pi, n)
    return np.stack((z + a * np.cos(t), y + b * np.sin(t)), 1)


class Canvas:
    """The face seen from the front: z and y in model units, drawn large and scaled down."""
    SCALE, LEFT, TOP, WIDE, HIGH = 160 if DRAFT else 440, -7.0, 112.6, 14.0, 13.0

    def __init__(self, skin, top=None):
        if top:
            self.HIGH, self.TOP = self.HIGH + top - self.TOP, top
        shape = int(self.HIGH * self.SCALE), int(self.WIDE * self.SCALE), 3
        self.image = np.empty(shape, np.float32)
        self.image[:] = skin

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

    def eye(self, s, spec):
        """One drawn eye; s = +1 their right. Coordinates run outward from the nose, so both eyes match. spec: see EYE."""
        e = {**EYE, **spec}
        ez, ey = e["at"]
        big = e["size"]
        at = lambda points: np.stack((s * (ez + big * np.asarray(points, float)[:, 0]), ey + big * np.asarray(points, float)[:, 1]), 1)
        upper, lower = bezier(e["upper"], 60), bezier(e["lower"], 60)
        opening = np.concatenate((upper, lower))
        white = self.mask(at(opening))
        self.fill(at(opening * (1.10, 1.25)), e["hollow"], .10, .45)
        for color, soft, strength, points in e["shadow"]:         # paint round the eye
            self.fill(at(points), color, soft, strength)
        self.paint(white, e["white"])
        self.fill(at(np.concatenate((upper, upper[::-1] - (0, e["lid"])))), e["white shade"], .02, .9, white)
        iz, iy, ia, ib = e["iris"]
        iz += e["gaze"] * s
        rim, main, dark, glow = e["colors"]
        self.paint(self.mask(at(oval(iz, iy, ia, ib))) * white, rim)
        inner = self.mask(at(oval(iz, iy, ia * .88, ib * .88))) * white
        self.paint(inner, main)
        self.paint(self.mask(at(oval(iz, iy + ib * .72, ia, ib * .62)), soft=.05) * inner, dark, .92)
        self.paint(self.mask(at(oval(iz, iy - ib * .55, ia * .62, ib * .36)), soft=.05) * inner, glow, .95)
        for k in np.linspace(0, 2 * np.pi, 25)[:-1]:              # fine rays, brighter below
            if np.sin(k) < .3:
                ray = np.array(((.42 * ia * np.cos(k), .42 * ib * np.sin(k)), (.82 * ia * np.cos(k), .82 * ib * np.sin(k)))) + (iz, iy)
                self.stroke(at(ray), (.01, .035, .01), glow, .5, inner)
        pz, py, pa, pb = e["pupil"]
        self.paint(self.mask(at(oval(iz + pz, iy + py, pa, pb))) * white, e["pupil color"])
        for z, y, a, b in e["lights"]:                            # the light falls from one side on both eyes
            self.paint(self.mask(oval(s * (ez + iz * big) + z * big, ey + (iy + y) * big, a * big, b * big)) * white, (255, 255, 252))
        self.paint(self.mask(at(np.concatenate((upper + (0, .02), upper[::-1] - (0, .17 + e["lid"] * .3))))) * white, e["ink"], .55)
        lash = np.concatenate((bezier(e["lash"], 50), bezier((e["lash"][-1], *e["wing"]), 14)[1:]))
        self.stroke(at(lash), e["lash wide"], e["ink"])
        for points, widths in e["lashes"]:                        # single lashes at the corner
            self.stroke(at(points), widths, e["ink"])
        for points, widths, color in e["lines"]:                  # lower lid, crease and anything else
            self.stroke(at(points), widths, color)


# The parts of an eye, in units from its middle, x outward from the nose. A person's file overrides what is theirs.
EYE = {
    "at": (2.72, 107.72), "size": 1.,
    "upper": ((-1.42, -.20), (-.95, .40), (.35, .76), (1.58, .46)),
    "lower": ((1.55, .42), (1.18, -.62), (-.35, -1.12), (-1.42, -.18)),
    "hollow": (170, 130, 110), "shadow": (), "white": (242, 244, 243), "white shade": (172, 182, 192), "lid": .34,
    "iris": (.02, .02, .80, .86), "gaze": 0., "colors": ((20, 62, 34), (56, 158, 62), (24, 84, 42), (150, 226, 92)),
    "pupil": (0, 0, .33, .40), "pupil color": (12, 14, 20),
    "lights": ((.27, .28, .19, .22), (-.28, -.38, .09, .10)),
    "ink": (30, 34, 36),
    "lash": ((-1.50, -.30), (-1.0, .36), (.35, .80), (1.65, .48)), "wing": ((1.88, .32), (2.05, .24)),
    "lash wide": (.07, .22, .30, .33, .36, .28, .02),
    "lashes": (((( 1.42, .20), (1.70, .10), (1.86, -.08)), (.14, .10, .01)),),
    "lines": (),
}


# Relief of a face, in units forward of the skull. The mouth and the tip of the nose are heights.
FORM = {"bridge": .52, "tip": .66, "tip y": 105.3, "nose wide": .58, "wings": .10, "socket": .30, "brow": .10, "lips": 1., "mouth y": 103.6,
        "chin": .12, "cheek": .14, "cheek y": 105.3}


# ------------------------------------------------------------------------------------------------------- the whole person

FACE_V = .70                                            # share of the atlas height that belongs to the skin
BEND = 1.35
EAR_BOX = (.02, .73, .22, .93)                          # atlas places (u0, v0, u1, v1)
CELLS = [(.26 + .15 * i, .74 + .08 * j, .39 + .15 * i, .80 + .08 * j) for j in range(3) for i in range(5)]


class Head:
    KEY = ""                                            # the character in native_human/index.json
    NAME = ""                                           # the new model; must end in _portrait_face
    TEXTURE = None                                      # other name for the pictures
    SKIN = np.array((209., 181., 159.))                 # the skin of the body: (basecol / 255) ** (1 / 2.2) * 255
    SHADE = np.array((160., 113., 95.))
    INK = (30, 34, 36)
    SCALP = (24, 31, 33)
    SKULL = None                                        # rows of y, front, side, back, roundness (2 = ellipse, less = pointed)
    CROWN = 6.3
    FORM = {}
    HAIRLINE = ((0, 113.2), (180, 102.8))               # (turn from the front, height)
    HAIRLINE_CAP = None                                 # the cap's own edge, if it is not .1 above the painted one
    NECK = (1.0, 3.05, 3.05, .22, 0.)                   # x of its middle, depth, half width; wider at the body, drawn in at the throat
    FEMALE_NECK = (.12, 2.54, 2.56, .09, .55)
    EAR = {"x": -1.0, "y": 106.25, "z": 6.0, "turn": 36, "size": 1.0}
    SWATCHES = {}                                       # {name: (kind, colour)}, kinds: metal wrap cloth
    CANVAS_TOP = None
    EYE_LINE = 107.7                                    # for tools/human_fit_hats.py
    HATS = ("A102", "A103", "A110", "A113", "A160", "A170", "A171")
    BANDS = ("A143", "A172")
    OWN_HATS = True                                     # keeps the hats that were made for this person alone, if there are any

    def __init__(self):
        table = np.array(self.SKULL, float)
        self.fine = np.linspace(table[0, 0], 110, 1200)
        self.lines = [self.curve(table[:, 0], table[:, i]) for i in range(1, 5)]
        self.rows = np.concatenate((np.linspace(96.8, 99.6, 6)[:-1], np.linspace(99.6, 101.5, 22)[:-1], np.linspace(101.5, 111.5, 70)[:-1],
                                    110 + self.CROWN * np.sin(np.linspace(np.arcsin(1.5 / self.CROWN), np.pi / 2, 18))))
        self.box = dict(zip(self.SWATCHES, CELLS))

    # ---- shape

    def curve(self, x, y):
        """A smooth line through the points that never overshoots them (monotone cubic)."""
        d = np.diff(y) / np.diff(x)
        m = np.concatenate((d[:1], np.where(d[1:] * d[:-1] > 0, 2 * d[1:] * d[:-1] / np.where(d[1:] + d[:-1] == 0, 1, d[1:] + d[:-1]), 0), (0,)))
        i = np.clip(np.searchsorted(x, self.fine, "right") - 1, 0, len(d) - 1)
        w = x[i + 1] - x[i]
        t = (self.fine - x[i]) / w
        return ((1 + 2 * t) * (1 - t) ** 2 * y[i] + t * (1 - t) ** 2 * w * m[i] + t * t * (3 - 2 * t) * y[i + 1] + t * t * (t - 1) * w * m[i + 1])

    def outline(self, y):
        y = np.asarray(y, float)
        front, side, back, power = [np.interp(np.minimum(y, 110), self.fine, line) for line in self.lines]
        c = np.sqrt(np.clip(1 - (np.clip(y - 110, 0, self.CROWN) / self.CROWN) ** 2, 1e-5, 1))
        return AXIS + (front - AXIS) * c, side * c, AXIS + (back - AXIS) * c, power

    def neck(self, c, s, y):
        middle, deep, side, wider, tuck = self.NECK         # an ellipse, seen from the axis of the skull
        more = wider * smooth(101.5, 99.3, y)
        tuck = tuck / 2 * smooth(99.5, 98.3, y)
        a, b, q = deep + more - tuck, side + more, AXIS - middle + tuck
        A, B, C = (c / a) ** 2 + (s / b) ** 2, c * q / a ** 2, (q / a) ** 2 - 1
        return (-B + np.sqrt(B * B - A * C)) / A

    def skull(self, theta, y):
        """Radius of the head and neck around the axis."""
        front, side, back, power = self.outline(y)
        c, s = np.cos(theta), np.sin(theta)
        reach = np.where(c > 0, front - AXIS, AXIS - back)
        head = (np.abs(c / np.maximum(reach, .01)) ** power + np.abs(s / np.maximum(side, .01)) ** power) ** (-1 / power)
        neck = self.neck(c, s, y)
        neck = neck * np.where(y > 106, .2, 1 - .8 * smooth(103.5, 106, y))
        k = .55                                             # a smooth union of the two
        d = np.clip(.5 + .5 * (head - neck) / k, 0, 1)
        return neck * (1 - d) + head * d + k * d * (1 - d)

    def features(self, z, y):
        """How far the face stands forward of the plain skull. FORM shapes it; a person may also write their own."""
        k = {**FORM, **self.FORM}
        u, eye, tip = np.abs(z), self.EYE_LINE, k["tip y"]
        end = smooth(tip - .65, tip - .20, y)                   # the nose stops under its tip
        out = k["bridge"] * bump(z, 0, k["nose wide"]) * smooth(eye + .9, tip + .4, y) * end
        out += k["tip"] * bump(z, 0, k["nose wide"] * .92) * bump(y, tip, .58) * end
        out += k["wings"] * bump(u, k["nose wide"] * .9, .32) * bump(y, tip - .2, .35)
        out += -k["socket"] * bump(u, 2.75, 1.5) * bump(y, eye, .95) + .10 * bump(u, 2.75, 1.2) * bump(y, eye, .75)
        out += k["brow"] * bump(u, 2.6, 1.9) * bump(y, eye + 1.75, .75)
        m = k["mouth y"]
        out += k["lips"] * (.10 * bump(y, m + .27, .22) + .13 * bump(y, m - .27, .24) - .09 * bump(y, m, .10)) * bump(z, 0, .95)
        out += k["chin"] * bump(y, 102.0, .5) * bump(z, 0, 1.1) - .10 * bump(y, 102.7, .35) * bump(z, 0, 1.25)
        return out + k["cheek"] * bump(u, 3.6, 1.45) * bump(y, k["cheek y"], 1.15)

    def hairline(self, turn):
        """Height of the cap's edge at a turn in degrees (+ = their right)."""
        t, y = np.array(self.HAIRLINE_CAP or self.HAIRLINE, float).T
        return np.interp(turn if t.min() < 0 else np.abs(turn), t, y) + (0 if self.HAIRLINE_CAP else .1)

    def face_point(self, t, y):
        theta = np.sign(t) * np.pi * np.abs(t) ** BEND
        r = self.skull(theta, y)
        x, z = AXIS + r * np.cos(theta), r * np.sin(theta)
        return np.stack((x + self.features(z, y) * smooth(.1, .6, np.cos(theta)), np.broadcast_to(y, x.shape), z), -1)

    def skin_at(self, z, y, off=0.):
        """The point of the face seen from the front at (z, y), off units in front of it."""
        theta = np.linspace(-1.5, 1.5, 1201)
        r = self.skull(theta, np.full(theta.shape, float(y)))
        i = np.argmin(np.abs(r * np.sin(theta) - z))
        x = AXIS + r[i] * np.cos(theta[i]) + float(self.features(np.float64(z), np.float64(y))) * smooth(.1, .6, np.cos(theta[i]))
        return np.array((x + off, y, z))

    def surface(self, theta, y):
        """The skin at an angle round the head: how far from its axis."""
        r = self.skull(theta, y)
        return r + self.features(r * np.sin(theta), y) * smooth(.1, .6, np.cos(theta)) * np.maximum(np.cos(theta), 0)

    def lay_mask(self, source, hole, eye, up):
        """A mask that was laid on a former face, laid on this one. hole: where its eyeholes were (from the middle, depth, middle); eye: this face's eyes'
        (distance from the middle, depth); up: how much higher it goes. Its thickness and drawing stay as they are."""
        model, _ = h.mesh(source)
        data = h.Mesh(bytes(model.data))
        p = model.points.copy()
        theta, r = np.arctan2(p[:, 2] - hole[2], p[:, 0] - AXIS), np.hypot(p[:, 0] - AXIS, p[:, 2] - hole[2])
        there, here = np.arctan2(hole[0], hole[1]), np.arctan2(eye, float(self.surface(np.float64(.30), np.float64(self.EYE_LINE))) * .955)
        k = here / there
        turn = np.sign(theta) * np.interp(np.abs(theta), (0, there, there * 2, np.pi), (0, there * k, there * (1 + k), np.pi))
        y = p[:, 1] + up
        cells = {}                                               # the inner side of the mask, felt in small cells
        a, b = np.round(theta / .07).astype(int), np.round(p[:, 1] / .45).astype(int)
        for i, j, d in zip(a, b, r):
            cells[i, j] = min(cells.get((i, j), 99), d)
        base = np.empty(len(p))
        for n, (t, q, i, j) in enumerate(zip(theta / .07, p[:, 1] / .45, a, b)):
            total = weight = 0
            for di in range(-2, 3):
                for dj in range(-2, 3):
                    d = cells.get((i + di, j + dj))
                    if d is not None:
                        w = np.exp(-((t - i - di) ** 2 + (q - j - dj) ** 2) / 1.6)
                        total, weight = total + w * d, weight + w
            base[n] = total / weight
        new = self.surface(turn, y) + .16 + np.maximum(r - base, -.10)
        data.stream[h.POSITION][:] = np.stack((AXIS + new * np.cos(turn), y, new * np.sin(turn)), 1)
        return data

    def add_face(self, part):
        t = np.linspace(-1, 1, 133)
        p = self.face_point(t[None, :], self.rows[:, None])
        v = np.linspace(FACE_V, 0, len(self.rows))
        uv = np.stack(np.broadcast_arrays((t[None, :] + 1) / 2, v[:, None]), -1)
        p = p.reshape(-1, 3)
        part.add(p, uv, outward(p, grid_faces(len(self.rows), len(t)), (AXIS, 108, 0)))

    @staticmethod
    def ear_shape(rho, phi):
        """Ear seen from the side: forward, up and thickness for a ring rho (0 middle .. 1 rim) and an angle."""
        c, s = np.cos(phi), np.sin(phi)
        wide = 1.12 + .24 * s - .10 * np.maximum(-s, 0)
        a = rho * wide * c * (1 - .10 * np.maximum(-s, 0)) - .10 * s
        b = rho * 1.95 * s
        front = smooth(.2, .9, c)                           # no rim where the ear grows out of the cheek
        rise = .10 + .34 * bump(rho, .86, .13) * (1 - .8 * front) - .22 * bump(rho, .25, .32) + .16 * bump(rho, .56, .10) * (1 - front)
        return a, b, rise * smooth(1.06, .97, rho)

    def add_ears(self, part, sides=(1, -1)):
        ear = {**Head.EAR, **self.EAR}
        rho, phi = np.linspace(.001, 1, 15), np.linspace(0, 2 * np.pi, 37)
        R, F = np.meshgrid(rho, phi, indexing="ij")
        a, b, rise = self.ear_shape(R, F)
        turn, size = np.radians(ear["turn"]), ear["size"]
        for side in sides:
            for back in (False, True):
                out = rise if not back else -.34 * smooth(1.0, .75, R)
                x = AXIS + ear["x"] + (a * np.cos(turn) + out * np.sin(turn) * .6) * size
                z = ear["z"] + (- a * np.sin(turn) + out * np.cos(turn)) * size
                p = np.stack((x + .10 * b * size, ear["y"] + b * size, side * z), -1).reshape(-1, 3)
                u0, v0, u1, v1 = EAR_BOX
                uv = np.stack((u0 + (u1 - u0) * (.5 + .40 * a / 1.36), v0 + (v1 - v0) * (.5 - .45 * b / 1.95)), -1)
                if back:
                    uv = np.full(uv.shape, (.5 * (u0 + u1), v1 - .006))
                f = grid_faces(len(rho), len(phi))
                n = np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]).sum(0)[2] * side
                part.add(p, uv, f if (n > 0) != back else f[:, ::-1])

    def add_things(self, part):
        """Ornaments, ties, beards' skin and so on, on the first material (use self.box[...])."""

    def make_hair(self):
        """The person's Hair."""
        raise NotImplementedError

    # ---- colour

    def paint_face(self):
        """The front drawing: a Canvas."""
        raise NotImplementedError

    def mark(self, skin, theta, y, z):
        """Paint on the unrolled head: rows of heights y, columns of angles theta, z the sideways position of each dot."""
        return skin

    def paint_skin(self):
        """The face atlas: the front drawing projected on the modelled face, plain skin round it, ears and swatches below."""
        c = self.paint_face()
        SKIN, SHADE = self.SKIN, self.SHADE
        sheet = np.empty((SIZE, SIZE, 3), np.float32)
        sheet[:] = SKIN
        high = int(SIZE * FACE_V) + 24
        v = (np.arange(high) + .5) / SIZE / FACE_V
        y = np.interp(v, np.linspace(0, 1, len(self.rows)), self.rows[::-1])
        t = (np.arange(SIZE) + .5) / SIZE * 2 - 1
        theta = np.sign(t) * np.pi * np.abs(t) ** BEND
        z = np.empty((high, SIZE), np.float32)
        for a in range(0, high, 256):
            z[a:a + 256] = self.skull(theta[None], y[a:a + 256, None]) * np.sin(theta)[None]
        small = cv2.resize(c.image, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        k = c.SCALE / 2
        Y = np.broadcast_to(y[:, None], z.shape).astype(np.float32)
        drawn = cv2.remap(small, (z - c.LEFT) * k - .5, (c.TOP - Y) * k - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        front = smooth(.15, .32, np.cos(theta))[None, :, None] * smooth(100.6, 101.4, Y)[..., None]
        skin = SKIN + (drawn - SKIN) * front
        # The jaw's soft shadow on the throat, gone before the collar, and hair colour on the scalp.
        turn = np.abs(np.degrees(theta))[None]
        under = smooth(101.35, 100.7, Y) * smooth(98.4, 100.4, Y) * smooth(120, 60, turn)
        skin = skin + (under * .34)[..., None] * (SHADE - skin)
        skin = self.mark(skin, theta, y, z)
        if self.HAIRLINE:
            at, line = np.array(self.HAIRLINE, float).T
            edge = np.interp(np.degrees(theta)[None] if at.min() < 0 else turn, at, line)
            skin = skin + smooth(edge - .06, edge + .06, Y)[..., None] * (np.array(self.SCALP) - skin)
        sheet[:high] = skin
        self.paint_ears(sheet)
        self.paint_swatches(sheet)
        return np.clip(sheet, 0, 255).astype(np.uint8)

    EAR_LINE = (104, 64, 56)

    def paint_ears(self, sheet):
        SKIN, SHADE = self.SKIN, self.SHADE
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
        ear += (line * .75)[..., None] * (np.array(self.EAR_LINE) - ear)
        sheet[v0:v1, u0:u1] = ear

    def paint_swatches(self, sheet):
        """Small cloths and metals for ornaments. v runs across a ribbon or round a tube, u along it."""
        pad = 24
        dice = np.random.default_rng(3)
        for name, (kind, color) in self.SWATCHES.items():
            u0, v0, u1, v1 = [int(x * SIZE) for x in self.box[name]]
            u, v = np.meshgrid((np.arange(u1 - u0) + .5) / (u1 - u0), (np.arange(v1 - v0) + .5) / (v1 - v0))
            color = np.array(color, float)
            dark, bright = color * (.45, .42, .45), color + (255 - color) * .42
            if kind == "metal":
                light = np.clip(.5 + .5 * np.cos(4 * np.pi * v), 0, 1)[..., None] ** 2
                out = color * .42 * (1 - light) + bright * light
            elif kind == "wrap":                                  # a cord wound round and round
                turns = 7
                s = (u * turns + .12 * np.sin(v * 2 * np.pi)) % 1
                out = color * (1 - .10 * np.sin(v * 2 * np.pi * 9)[..., None]) + (bump(s, .42, .14) * .55)[..., None] * (bright - color)
                out = out + (np.maximum(bump(s, 0, .07), bump(s, 1, .07)) * .85)[..., None] * (dark * .6 - out)
            else:                                                 # cloth with folds along it and a drawn hem
                out = np.broadcast_to(color, (*u.shape, 3)).copy()
                for _ in range(6):
                    m, a = dice.uniform(.12, .88), dice.uniform(-.1, .8)
                    fold = bump(v, m + .10 * np.sin(u * dice.uniform(3, 9) + dice.uniform(0, 6)), dice.uniform(.03, .08)) * smooth(a, a + .1, u) * smooth(a + dice.uniform(.25, .6), a + .15, u)
                    out += (fold * .6)[..., None] * ((dark if dice.random() < .55 else bright) - out)
                hem = smooth(.90, .95, np.abs(v * 2 - 1))
                out += (hem * .8)[..., None] * (dark * .55 - out)
            sheet[v0 - pad:v1 + pad, u0 - pad:u1 + pad] = np.pad(out, ((pad, pad), (pad, pad), (0, 0)), "edge")

    TONES = {"light": (0, 1, 2, 3), "plain": (4, 5, 6), "mid": (7, 8, 9), "dark": (10,), "under": (11,)}
    HAIR = {}                                           # {tone: colour}
    HAIR_INK = (9, 15, 17)
    SHINE = {"light": ((134, 200, 112), .88)}           # {tone: (colour of the light, strength)}
    TIPS = None                                         # colour the tips fade to, and how much
    PAINT_SEED = 21
    RIM = .85                                           # how dark the drawn edge of a lock is
    LINES = 5                                           # drawn lines on a lock
    FINE = True                                         # a second, softer light and thin bright hairs

    def paint_hair(self):
        """Twelve locks side by side: with the light on them, plain, for the lower layers, scalp, underside."""
        dice = np.random.default_rng(self.PAINT_SEED)
        wide = SIZE / STRIPS
        INK = np.array(self.HAIR_INK, float)
        sheet = np.empty((SIZE, SIZE, 3), np.float32)
        v = (np.arange(SIZE) + .5) / SIZE
        for strip in range(STRIPS):
            kind = next(k for k, group in self.TONES.items() if strip in group)
            x0, x1 = int(round(strip * wide)), int(round((strip + 1) * wide))
            u = (np.arange(x1 - x0) + .5) / (x1 - x0)
            U, V = np.meshgrid(u, v)
            lock = np.empty((*U.shape, 3), np.float32)
            lock[:] = self.HAIR[kind]
            body = 1 - .30 * smooth(.30, .0, V) + .06 * np.sin(U * 9 + strip)
            body *= 1 - .16 * smooth(.35, .95, np.abs(U * 2 - 1))
            lock *= body[..., None]
            plain = kind.startswith(("dark", "under"))
            if not plain:
                for _ in range(4):                          # broad paler and darker strands
                    m, w = dice.uniform(.12, .88), dice.uniform(.05, .12)
                    sway = m + .03 * np.sin(V * dice.uniform(2, 5) + dice.uniform(0, 6))
                    lock *= (1 + dice.choice((.16, .12, -.20)) * bump(U, sway, w) * smooth(0, .2, V))[..., None]
                if self.TIPS:
                    lock += (smooth(.55, 1., V) * self.TIPS[1])[..., None] * (np.array(self.TIPS[0]) - lock)
                for _ in range(self.LINES):                 # drawn lines, thick to thin
                    m, a = dice.uniform(.10, .90), dice.uniform(0, .55)
                    b = a + dice.uniform(.25, .60)
                    sway = m + (.5 - m) * .35 * smooth(.5, 1, V) + .02 * np.sin(V * dice.uniform(2, 6) + dice.uniform(0, 6))
                    w = dice.uniform(.005, .013) * np.clip(np.minimum((V - a) / .08, (b - V) / .2), 0, 1)
                    line = np.clip((w - np.abs(U - sway)) / .003 + .5, 0, 1) * (w > 0)
                    lock += (line * .85)[..., None] * (INK - lock)
                if self.FINE:
                    pale = lock + (255 - lock) * .30
                    for _ in range(6):                      # thin bright hairs
                        m, a = dice.uniform(.10, .90), dice.uniform(.1, .6)
                        b = a + dice.uniform(.15, .40)
                        sway = m + (.5 - m) * .35 * smooth(.5, 1, V) + .02 * np.sin(V * dice.uniform(2, 6) + dice.uniform(0, 6))
                        w = dice.uniform(.004, .009) * np.clip(np.minimum((V - a) / .1, (b - V) / .1), 0, 1)
                        lock += ((np.clip((w - np.abs(U - sway)) / .004 + .5, 0, 1) * (w > 0)) * .75)[..., None] * (pale - lock)
            if kind in self.SHINE:
                color, strength = self.SHINE[kind]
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
                if self.FINE:                                # a soft gleam round the drawn light
                    gleam = bump(V, middle, .085) * smooth(1, .55, np.abs(U * 2 - 1))
                    lock += (gleam * .30 * strength)[..., None] * (np.array(color) - lock)
                lock += (green * strength)[..., None] * (np.array(color) - lock)
            if not kind.startswith("under"):
                rim = smooth(.93, .985, np.abs(U * 2 - 1))
                lock += (rim * self.RIM)[..., None] * (INK - lock)
            sheet[:, x0:x1] = lock
        return np.clip(sheet, 0, 255).astype(np.uint8)

    # ---- bands and bows

    def band(self, part, hair, height, wide, box, off=.10, thick=.22, over=(5, 9), steps=96, tag=1):
        """A cloth band laid round the hair as it is modelled. height(turn): the middle of the band at a turn in degrees.

        Locks tagged as over (5: hair that falls over a band) are not lain upon. Returns the band's middle line."""
        p, _, _, _, tags = hair.part.join()
        p = p[~np.isin(tags, over)]
        q = self.lie.out(p)
        turn = np.degrees(np.arctan2(q[:, 2], q[:, 0]))
        far = np.linalg.norm(q, axis=1)
        turns = np.linspace(-180, 180, steps + 1)[:-1]
        base = np.array([self.lie.on(t, height(t)) for t in turns])
        up = np.array([self.lie.on(t, height(t) + .6) - self.lie.on(t, height(t) - .6) for t in turns])
        up /= np.linalg.norm(up, axis=1, keepdims=True)
        rest = np.linalg.norm(self.lie.out(base), axis=1)
        reach = np.zeros(steps)
        for i, t in enumerate(turns):
            near = (np.abs((turn - t + 180) % 360 - 180) < 3.5) & (np.abs(p[:, 1] - base[i, 1]) < wide * .36)
            reach[i] = np.quantile(far[near], .94) if near.sum() > 4 else rest[i]
        reach = np.clip(reach, rest - .3, rest + 2.2)
        for _ in range(5):
            reach = np.maximum(reach, (np.roll(reach, 1) + np.roll(reach, -1)) / 2)          # a taut cloth spans the hollows
        for _ in range(3):
            reach = (np.roll(reach, 1) + 2 * reach + np.roll(reach, -1)) / 4
        out = self.lie.out(base) / rest[:, None]
        path = base + out * (reach - rest + off)[:, None]
        ribbon(part, path, up, wide, thick, box, closed=True, tag=tag)
        return turns, path, up

    def bow(self, part, at, out, up, box, loops=1.0, tails=((.35, 4.5), (-.45, 3.8)), wide=1.3, tag=1):
        """A tied bow at a point: two loops to the sides, a knot, two tails. out: away from the head; up: its upright."""
        at, out, up = (np.asarray(v, float) for v in (at, out, up))
        out = out / np.linalg.norm(out)
        up = up - out * (up @ out)
        up /= np.linalg.norm(up)
        side = np.cross(up, out)
        at = at + out * .25
        for s in (1, -1):
            loop = [(0, 0, .25), (.9, .15, .85), (1.9, .30, .95), (2.45, .30, .45), (1.9, .22, -.02), (.9, .08, -.05), (0, 0, .05)]
            path = np.array([at + (side * s * a + up * b + out * c) * loops for a, b, c in loop])
            path = spline(path, 30)
            t = np.linspace(0, 1, 30)
            ribbon(part, path, up + side * s * -.12, wide * loops * (.42 + .85 * np.sin(np.pi * t) ** .8), .14, box, tag=tag)
        for lean, long in tails:
            path = spline([at, at + side * lean * 1.2 + up * -.6 + out * .45, at + side * lean * 2.2 - up * long * .5 + out * .35, at + side * lean * 2.6 - up * long + out * .15], 24)
            ribbon(part, path, side + out * .15, wide * np.linspace(.6, 1.0, 24), .12, box, tag=tag)
        ball(part, at + out * .15, (.42, .55, .5), box, np.stack((out, up, side), 1), tag=tag)

    # ---- files

    @staticmethod
    def save_accessory(folder, name, part, texture):
        """One more model on the head bone (a hachimaki, say), painted with one of the head's own pictures."""
        like = "native_human/trav_mitsue_portrait_face"
        model, _ = h.mesh(like)
        p, uv, n, f, _ = Head.mirror([part])[0].join()
        bones, weight = np.zeros((len(p), 4), int), np.zeros((len(p), 4), int)
        bones[:, 0], weight[:, 0] = model.bones.index("head"), 255
        streams = {h.POSITION: p, h.NORMAL: np.clip(np.round(n * 32767), -32767, 32767), h.UV: uv, h.WIDX: bones, h.WEIGHT: weight}
        folder = Path(folder)
        (folder / f"{name}.mdl").write_bytes(repair.write(model, streams, [f]))
        text = h.read(f"resource/{like}.pm").decode("utf8").replace("\r", "")
        text = re.sub(r'modeldata = "[^"]+"', f'modeldata = "{name}.mdl"', text)
        text = re.sub(r'texture0 = .*', f'texture0 = "tex/{texture}"', text)
        (folder / f"{name}.pm").write_bytes(text.encode())

    def save(self, folder, name, parts, textures):
        """Write NAME.mdl and NAME.pm: slot 0 face, ears and ornaments, slot 1 hair."""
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

    @staticmethod
    def mirror(parts):
        for part in parts:
            part.p = [p * (1, 1, -1) for p in part.p]
            part.n = [n * (1, 1, -1) for n in part.n]
            part.f = [f[:, ::-1] for f in part.f]
        return parts

    def build(self):
        face = Part()
        self.add_face(face)
        self.add_ears(face)
        self.add_things(face)
        return self.mirror((face, self.make_hair().part))

    def pressed(self, parts, hats, least=110.5):
        """The same head under a hat: hair that would come through the hat is drawn in; what is tagged 9 is tucked away.

        hats: [(model, is it a helmet, how it is scaled and moved onto this head or None)]; several share the least room."""
        turns, rises = 90, 45
        middle = self.lie.middle
        room = np.full((turns, rises), np.inf)
        n = 9
        for hat, helmet, fit in hats:
            keep = least
            points = h.mesh(hat)[0].points
            if fit is not None:
                points = points * fit[:3] + fit[3:]
            if fit is not None and not helmet:              # the ties below the rim do not press
                far = np.hypot(points[:, 0] - middle[0], points[:, 2] - middle[2])
                keep = np.median(points[far > .93 * far.max(), 1]) + .5
            tri = points[np.vstack(h.mesh(hat)[0].faces).astype(int)]
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    q = tri[:, 0] + (tri[:, 1] - tri[:, 0]) * i / n + (tri[:, 2] - tri[:, 0]) * j / n
                    q = q[(q[:, 1] > keep) | (helmet & (q[:, 0] < -1.5))] - middle     # not the ties and tassels
                    far = np.linalg.norm(q, axis=1)
                    a = ((np.arctan2(q[:, 2], q[:, 0]) / (2 * np.pi) + 1) % 1 * turns).astype(int) % turns
                    e = np.clip(((np.arcsin(q[:, 1] / far) / np.pi + .5) * rises).astype(int), 0, rises - 1)
                    np.minimum.at(room, (a, e), far)
        wide = room.copy()
        for da in (-1, 0, 1):
            wide = np.minimum(wide, np.roll(room, da, 0))
        room = np.minimum(wide, np.minimum(np.concatenate((wide[:, 1:], wide[:, -1:]), 1), np.concatenate((wide[:, :1], wide[:, :-1]), 1)))
        gentle = any(fit is not None for _, _, fit in hats)      # hats that were not made for this head: no steps in what presses
        if gentle:
            pad = np.minimum(np.concatenate((room[-8:], room, room[:8])), 13).astype(np.float32)
            pad = cv2.erode(pad, np.ones((3, 3), np.uint8))
            soft_room = cv2.GaussianBlur(pad, (0, 0), 1.3, borderType=cv2.BORDER_REPLICATE)
        out = []
        for part in parts:
            p, uv, normal, f, tag = part.join()
            q = p - middle
            far = np.linalg.norm(q, axis=1)
            a = ((np.arctan2(q[:, 2], q[:, 0]) / (2 * np.pi) + 1) % 1 * turns).astype(int) % turns
            e = np.clip(((np.arcsin(q[:, 1] / np.maximum(far, 1e-6)) / np.pi + .5) * rises).astype(int), 0, rises - 1)
            limit = np.minimum(room[a, e], 99) - .25
            if gentle:
                u = (np.arctan2(q[:, 2], q[:, 0]) / (2 * np.pi) + 1) % 1 * turns - .5 + 8
                v = np.clip((np.arcsin(q[:, 1] / np.maximum(far, 1e-6)) / np.pi + .5) * rises - .5, 0, rises - 1)
                i, j = np.floor(u).astype(int), np.minimum(np.floor(v).astype(int), rises - 2)
                du, dv = u - i, v - j
                limit = ((soft_room[i, j] * (1 - dv) + soft_room[i, j + 1] * dv) * (1 - du) + (soft_room[i + 1, j] * (1 - dv) + soft_room[i + 1, j + 1] * dv) * du) - .25
                limit = np.where(limit > 12.4, 99, limit)
            soft = np.maximum(limit - .9, 1)
            # the locks keep their order while they are squeezed into the last bit of room
            new = np.where(far > soft, soft + .9 * (1 - np.exp(-(far - soft) / .9)), far)
            new = np.where(tag != 1, new, far)
            fresh = Part()
            fresh.add(middle + q * (new / np.maximum(far, 1e-6))[:, None], uv, f[~(tag[f] == 9).any(1)], normal, 0)
            fresh.tag = [tag]
            out.append(fresh)
        return out

    def pictures(self):
        return [f"{self.TEXTURE or self.NAME}_{k}_srgb.png" for k in ("skin", "hair")]

    def write_pictures(self, folder):
        (folder / "tex").mkdir(parents=True, exist_ok=True)
        for name, sheet in zip(self.pictures(), (self.paint_skin(), self.paint_hair())):
            cv2.imwrite(str(folder / "tex" / name), sheet[..., ::-1], (cv2.IMWRITE_PNG_COMPRESSION, 1 if DRAFT else 9))

    def wrap(self, parts, hats, m, fit, source):
        """A cloth band drawn tight round this head: at its lower and its upper edge it follows the hull of the hair."""
        model, _ = h.mesh(source)
        data = h.Mesh(bytes(model.data))
        s = np.array(fit)
        p = model.points * s[:3] + s[3:]
        low, high = p[:, 1].min(), p[:, 1].max()
        if high - low > 5:                                       # tails hang from this one
            low = high - 2.4
        points = []
        for part in parts:
            q, _, _, f, tag = part.join()
            keep = f[~(tag[f] == 9).any(1)]
            points.append(hats.surface(q, keep))
        q = np.concatenate(points) - (m["x"], 0, m["z"])
        turns = 120
        a = np.round(np.arctan2(q[:, 2], q[:, 0]) / (2 * np.pi) * turns).astype(int) % turns
        far = np.hypot(q[:, 0], q[:, 2])
        angle = np.arange(turns) / turns * 2 * np.pi
        edges = []
        for y in (low, high):
            row = np.abs(q[:, 1] - y) < .35
            reach = np.zeros(turns)
            for i in range(turns):
                near = far[row & (np.minimum((a - i) % turns, (i - a) % turns) < 2)]
                reach[i] = np.quantile(near, .90) if len(near) > 4 else 0
            reach = np.where(reach > 0, reach, np.median(reach))
            outline = np.stack((np.cos(angle), np.sin(angle)), 1) * reach[:, None]
            corner = cv2.convexHull(outline.astype(np.float32))[:, 0].astype(float)
            nxt = np.roll(corner, -1, 0)
            normal = np.stack((nxt[:, 1] - corner[:, 1], corner[:, 0] - nxt[:, 0]), 1)
            normal *= np.sign((normal * corner).sum(1))[:, None]
            d = (normal * corner).sum(1)
            slope = normal @ np.stack((np.cos(angle), np.sin(angle)))
            edge = np.where(slope > 1e-9, d[:, None] / np.maximum(slope, 1e-9), np.inf).min(0)
            for _ in range(2):
                edge = (np.roll(edge, 1) + 2 * edge + np.roll(edge, -1)) / 4
            edges.append(edge + .07)
        c = p - (m["x"], 0, m["z"])
        turn = np.arctan2(c[:, 2], c[:, 0]) / (2 * np.pi) * turns
        up = np.clip((p[:, 1] - low) / (high - low), 0, 1)
        lay = lambda edge: np.interp(turn, np.arange(turns), edge, period=turns)
        own = np.hypot(c[:, 0], c[:, 2])
        ring = p[:, 1] > low - .01
        b = np.round(turn).astype(int) % turns
        inner = np.full(turns, np.inf)
        np.minimum.at(inner, b[ring], own[ring])
        good = np.isfinite(inner)
        inner = np.interp(np.arange(turns), np.flatnonzero(good), inner[good], period=turns)
        new = lay(edges[0]) * (1 - up) + lay(edges[1]) * up + np.maximum(own - lay(inner), 0)
        c[:, [0, 2]] *= (new / np.maximum(own, 1e-6))[:, None]
        data.stream[h.POSITION][:] = c + (m["x"], 0, m["z"])
        return data

    def install(self):
        """The head, its variants and the index entries. Changes only the lines about this person."""
        import human_fit_hats as hats
        human, tailoring = h.PROJECT / "resource/native_human", h.PROJECT / "resource/native_tailoring"
        parts, names = self.build(), self.pictures()
        print("triangles: face and ornaments %d, hair %d" % self.save(human, self.NAME, parts, names))
        self.write_pictures(human)
        path = human / "index.json"
        text = path.read_bytes().decode()
        people = json.loads(text)
        record = people[self.KEY]
        shown = lambda: f'"{self.KEY}": ' + json.dumps(record, indent=2, ensure_ascii=False).replace("\n", newline + "  ")
        newline = "\r\n" if "\r\n" in text else "\n"
        old, before = record["face"], shown()
        assert text.count(before) == 1
        record["face"] = self.NAME
        self.person_entry(record)
        path.write_bytes(text.replace(before, shown()).encode())
        self.accessory(human)
        path = tailoring / "index.json"
        text = path.read_bytes().decode()
        index = json.loads(text)
        fits = index["headFits"]
        for kind in self.HATS:
            if not self.OWN_HATS:
                fits.pop(f"{self.KEY}:{kind}", None)
            record = fits.get(f"{self.KEY}:{kind}")
            if record:
                variant = f"{self.NAME}_{kind.lower()}"
                self.save(human, variant, self.pressed(parts, [("native_tailoring/" + record["mesh"], kind in hats.HELMET, None)]), names)
                record["face"] = variant
        for kind in self.BANDS:                                  # the closed rings were made for a former, smooth hair
            fits.pop(f"{self.KEY}:{kind}", None)
        h.table.cache_clear()
        h.mesh.cache_clear()
        m = hats.measure(self.NAME)
        print({k: round(float(v), 2) for k, v in m.items()})
        fit = hats.fits(m)
        seat = {}
        shared = [kind for kind in self.HATS if f"{self.KEY}:{kind}" not in fits]
        if shared:                                              # hats in the common size, scaled onto this head
            for group in (hats.WIDE, hats.HELMET):
                worn = [kind for kind in shared if kind in group]
                variant = f"{self.NAME}_{'helmet' if group is hats.HELMET else 'hat'}"
                self.save(human, variant, self.pressed(parts, [(hats.model_of(kind), kind in hats.HELMET, np.array(fit[kind])) for kind in worn]), names)
                seat.setdefault("faces", {}).update({kind: variant for kind in worn})
                seat.update({kind: fit[kind] for kind in worn})
        for kind in self.BANDS:
            source = f"native_tailoring/trav_gendo_{kind}_approved_brow"
            seat[kind] = hats.write_model("native_tailoring", h.read(f"resource/{source}.pm"), f"{self.NAME.replace('_portrait_face', '')}_{kind}_wrap",
                                          self.wrap(parts, hats, m, fit[kind], source))
        seat["mask"] = hats.mask_fit(self.NAME)
        seat.update({item: hats.eye_mask_fit(self.NAME, item) for item in hats.HOLES})
        index["hatFits"].pop(old, None)
        index["hatFits"][self.NAME] = seat
        self.more_index(index, parts, names)
        compact = lambda value: json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        for key in ("headFits", "hatFits", "maskFits", "costumeHeads", "costumeAccessories"):
            if index[key] != json.loads(text)[key]:
                text = hats.put(text, key, index[key], compact)
        path.write_bytes(text.encode())

    def accessory(self, folder):
        """Models of their own that belong to this head."""

    def person_entry(self, record):
        """What else changes in the person's entry of native_human/index.json."""

    def more_index(self, index, parts, names):
        """What else hangs on this head (costume heads, masks of their own)."""

    def main(self):
        if "--install" in sys.argv:
            assert not DRAFT
            return self.install()
        out = Path(sys.argv[1])
        parts = self.build()
        print("triangles: face and ornaments %d, hair %d" % self.save(out, self.NAME, parts, self.pictures()))
        self.accessory(out)
        if "--mesh" not in sys.argv:
            self.write_pictures(out)
