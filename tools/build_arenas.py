"""Battle arenas that were a bare floor seen from above get a place around them (user 2026-12-19: "battel arenas should
never be that dark"; "i would prefer the 3d generated building parts and bright vibrant colors"). 2026-12-22.

Each arena is one built set (ground, backdrop wall, deck or shore) plus props that other maps already use, a clear
light and the lower camera of the newer arenas (M826, M840). The painted panorama of the map stands behind it.
Writes native_environment/mini_arena_*.pm/.mdl, tex/mini_ar_*.png, their rows in native_environment/index.json, the
rt_arena_* lights in renderset.json, mapbg/arena_*.webp, and the camera and light of the maps in data/map.json.

../venv/Scripts/python -X utf8 -E tools/build_arenas.py [M800 ...] | --maps | --check
(after gen_maps.py has rebuilt map.json: --maps puts the camera, light and sky rows back)

Units: x east, y north (away from the camera), z up; world units (two map cells). The fight is at (32, 32), floor .5."""
import copy
import json
from math import cos, pi, sin
from pathlib import Path
import shutil
import sys

import numpy as np
from PIL import Image, ImageDraw

R = Path(__file__).resolve().parents[1]
PROJECT = R / "_tools/rpgcobo-tool/project"
ENV = PROJECT / "resource/native_environment"
F = .5                                                                      # the floor the fighters stand on
PLAN = {}                                                                   # map -> light, sky picture, how far it moves up
#   good sets that were looked down on from above, so that only their floor showed
LOWER = "M794 M797 M798 M799 M810 M813 M815 M819 M821 M828 M829 M844 M846 M887 M890 M896".split()
#   the Shadowlands had one arena for 115 groups: which map fights where (the rest stay at M817)
SHADOWS = ["M817", "M801", "M802", "M803", "M805"]
PLACE = {"M171": "M802", "M172": "M805", "M173": "M802", "M459": "M801", "M465": "M802", "M466": "M803", "M467": "M801", "M468": "M802", "M469": "M805",
         "M184": "M803", "M461": "M803", "M462": "M808", "M186": "M847"}
CAMERA = {"hpb": [0, 9.0, 0], "fovy": 29.5, "viewport": 8.88, "yoffs": 1.07}

DAY, DUSK, NIGHT, HALL, CAVE = "rt_arena_day", "rt_arena_dusk", "rt_arena_night", "rt_arena_hall", "rt_arena_cave"
#        id: sun colour, sun power, heading, pitch, sky colour, sky power, haze
LIGHTS = {DAY: (0xfff3dcff, 2300, -38, 52, 0xf2f6ffff, 640, .0006), DUSK: (0xffc79aff, 2200, -52, 34, 0xffe2e0ff, 620, .0008),
          NIGHT: (0xb8ccffff, 1750, -30, 50, 0xb9ccffff, 640, .0008), HALL: (0xffe9c8ff, 1900, -24, 58, 0xfff2e2ff, 760, .0),
          CAVE: (0xd8e6ffff, 1500, -20, 60, 0xcfe0ffff, 760, .0)}

TREES = {"green": ["traveler_diorama_pine", "tortoise_prop_cedar", "smi_prop_matsu", "wls_prop_zelkova", "wls_prop_pine"],
         "cedar": ["smi_prop_cedar", "smi_prop_ancient", "thunder_prop_cedar", "fever_mori_cedar_clear_root"],
         "autumn": ["iuchi_diorama_autumn_maple", "traveler_diorama_maple", "iuchi_diorama_birch", "wls_prop_zelkova"],
         "cherry": ["yr400_prop_cherry", "capital_cherry", "yr400_prop_pine"],
         "snow": ["castle_snow_pine_clear_root", "akodo_winter_pass_pine", "castle_snow_pine_clear_root"],
         "coast": ["coast_pine", "phx_coast_juniper_rooted", "tortoise_prop_juniper"],
         "dead": ["phoenix_east_dead_cedar_rooted", "scorp2_m_shadowlands_dead_cedar"]}
LOW = {"green": ["wind_grass", "coast_flowers", "smi_prop_bracken", "wind_grass"], "camellia": ["treaty_camellia_red", "treaty_camellia_white", "wind_grass"],
       "reed": ["whk_tide_reeds", "wls_prop_reeds", "sgf_prop_reed"], "snow": ["winter_river_frost_reed", "treaty_camellia_red", "castle_tamori_stones"],
       "rock": ["shore_talus", "tortoise_prop_boulders", "phx_coast_tide_boulders"], "taint": ["scorp2_m_shadowlands_thorns", "scorp2_m_tainted_poppy_clump"]}


# --------------------------------------------------------------------------------------------------- building
class Arena:
    def __init__(self, mid, light=DAY, seed=None):
        from export_coast import Geometry
        self.mid, self.light = mid, light
        self.g, self.props, self.pools, self.water, self.sea_mode = Geometry(), [], [], None, "calm"
        self.rng = np.random.default_rng(seed or int(mid[1:]))
        self.h = lambda x, y: F

    # ground
    def land(self, m, rise=1.6, back=60., s=5., wave=.35, z=F):
        """flat where they fight, rolling up behind"""
        a, b = self.rng.uniform(0, 6, 2)

        def h(x, y):
            t = max(0., min(1., (y - 37.) / 16.))
            side = max(0., min(1., (abs(x - 32.) - 11.) / 12.)) * (1. if y > 30 else 0.)
            k = max(t, side * .5)
            return z + k * k * (3 - 2 * k) * (rise + wave * (sin(x * .23 + a) + cos(x * .11 + y * .19 + b)))
        self.h = h
        xs, ys = np.arange(-14, 79, 3.), np.concatenate((np.arange(9, 36, 4.5), np.arange(36, back + .1, 2.)))
        for x0, x1 in zip(xs, xs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                self.g.quad([(x, y, h(x, y)) for x, y in q], [(x / s, y / s) for x, y in q], m)
        return self

    def path(self, m, y0=29.6, y1=35.2, s=5., lift=.012, x0=-14., x1=78.):
        """a road along the fight, with an uneven edge"""
        n = 72
        xs = np.linspace(x0, x1, n + 1)
        e = [np.convolve(self.rng.uniform(-.5, .5, n + 9), np.ones(5) / 5, "same")[4:n + 5] * 1.7 for _ in range(2)]
        for i in range(n):
            a, b = (xs[i], y0 + e[0][i], y1 + e[1][i]), (xs[i + 1], y0 + e[0][i + 1], y1 + e[1][i + 1])
            for t0, t1 in ((0., .5), (.5, 1.)):
                q = [(a[0], a[1] + (a[2] - a[1]) * t0), (b[0], b[1] + (b[2] - b[1]) * t0), (b[0], b[1] + (b[2] - b[1]) * t1), (a[0], a[1] + (a[2] - a[1]) * t1)]
                self.g.quad([(x, y, self.h(x, y) + lift) for x, y in q], [(x / s, y / s) for x, y in q], m)
        return self

    def patches(self, m, n=26, size=(.7, 2.0), box=(8, 56, 20, 46), s=4., lift=.008):
        """uneven patches of a second colour, so the ground isn't one tone"""
        for i in range(n):
            cx, cy, r = self.rng.uniform(box[0], box[1]), self.rng.uniform(box[2], box[3]), self.rng.uniform(*size)
            f = self.rng.uniform(0, 6.28, 3)
            k = [1 + .16 * sin(2 * j * pi / 14 + f[0]) + .12 * sin(3 * j * pi / 14 + f[1]) + .07 * sin(5 * j * pi / 14 + f[2]) for j in range(28)]
            p = [(cx + r * 1.7 * k[j] * cos(j * pi / 14), cy + r * k[j] * sin(j * pi / 14)) for j in range(28)]
            zz = max(self.h(x, y) for x, y in p + [(cx, cy)]) if cy < 37 and abs(cx - 32) < 11 else None
            for j in range(0, 28, 2):
                q = [(cx, cy), p[j], p[(j + 1) % 28], p[(j + 2) % 28]]
                self.g.quad([(x, y, (zz or self.h(x, y) + .02) + lift + i * .0004) for x, y in q], [(x / s, y / s) for x, y in q], m)
        return self

    # props
    def put(self, name, x, y, s=1., yaw=0., dz=0.):
        self.props.append([name, round(x, 2), round(self.h(x, y) + dz, 3), round(y, 2), round(s, 3), round(yaw, 3)])
        return self

    def grove(self, kind, n=16, y=(43, 58), x=(3, 61), s=(.95, 1.45), gap=None):
        """a loose row of trees, evenly spread, never two in one place; gap = (x0, x1) kept open"""
        names = kind if isinstance(kind, list) else TREES[kind]
        for i in range(n):
            px = x[0] + (x[1] - x[0]) * (i + self.rng.uniform(.15, .85)) / n
            if gap and gap[0] < px < gap[1]:
                continue
            self.put(names[i % len(names)], px, self.rng.uniform(*y), self.rng.uniform(*s), self.rng.uniform(0, 6.28))
        return self

    def low(self, kind, n=34, box=(12, 52, 37, 46), s=(.8, 1.3)):
        names = kind if isinstance(kind, list) else LOW[kind]
        for i in range(n):
            self.put(names[int(self.rng.integers(len(names)))], self.rng.uniform(box[0], box[1]), self.rng.uniform(box[2], box[3]),
                     self.rng.uniform(*s), self.rng.uniform(0, 6.28))
        return self

    def front(self, kind, n=14, s=(.7, 1.05)):
        """a little growth at the picture's lower edge"""
        return self.low(kind, n, (23, 41, 24.4, 26.2), s)

    def lamp(self, name, x, y, s=1.1, glow=1.0, colour=None, reach=4.6, power=5.):
        self.put(name, x, y, s)
        self.pools.append([round(x, 2), round(self.h(x, y) + glow, 2), round(y - .25, 2), reach, power] + ([colour] if colour else []))
        return self

    # built backdrops
    def wall(self, y=47., h=4.2, stone="stone", cloth="cloth_crab", top=True, gate=None, x0=-14., x1=78.):
        """a castle wall across the back: stone foot, white plaster, tiled coping, banners"""
        g, z = self.g, F + 1.2
        for a, b in ([(x0, x1)] if gate is None else [(x0, gate - 4.2), (gate + 4.2, x1)]):
            B.box(g, a, b, y, y + 2.2, F - .5, z + h * .52, stone, s=5.)
            if top:
                B.box(g, a, b, y + .3, y + 1.8, z + h * .52, z + h, "plaster", s=3.)
                B.box(g, a, b, y + .24, y + 1.8, z + h * .52, z + h * .52 + .2, "dark")
                B.roof(g, a, b, y + .3, y + 1.8, z + h + .1, .8, .5, inset=.01)
            for x in np.arange(a + 3, b - 2, 7.):
                if top:
                    B.box(g, x - .25, x + .25, y + .22, y + .3, z + h * .68, z + h * .86, "dark")
                if cloth:
                    B.banner(g, x + 3, y - .5, F + 2.4, 2.5, cloth, 1.1)
        return self

    def hall(self, floor="tatami", panels="shoji", cloth="crimson", y=43., bays=9, w=4.2, height=5.4, carpet=None, beam="dark", s=2.):
        """a room: floor, a wall of lit paper screens between pillars, beams, hangings"""
        g, x0 = self.g, 32 - bays * w / 2
        B.ground(g, x0 - 8, 72 - x0, 8, y, floor, F, s, 6.)
        if carpet:
            B.box(g, 8, 56, 28.7, 35.3, F, F + .02, carpet, s=4.)
            for yy in (28.9, 34.9):
                B.box(g, 8, 56, yy, yy + .2, F + .02, F + .03, "gold")
        B.box(g, x0 - 8, 72 - x0, y + .3, y + .6, F, F + 9.5, "plaster", s=4.)
        B.box(g, x0 - 8, 72 - x0, y - .15, y + .3, F, F + .28, beam)
        for i in range(bays):
            a = x0 + i * w
            if panels:
                for k in range(2):
                    u0, u1 = a + .28 + k * (w - .56) / 2, a + .28 + (k + 1) * (w - .56) / 2
                    B.box(g, u0 + .03, u1 - .03, y + .12, y + .2, F + .28, F + 3.5, "ar_" + panels, s=1.)
                    g.quad([(u0, y + .1, F + .3), (u1, y + .1, F + .3), (u1, y + .1, F + 3.5), (u0, y + .1, F + 3.5)],
                           [(0, 0), (1, 0), (1, 1), (0, 1)], "ar_" + panels)
            B.box(g, a + .3, a + w - .3, y + .1, y + .3, F + 4.1, F + 4.9, "ar_lattice", s=1.)
        for i in range(bays + 1):
            B.box(g, x0 + i * w - .22, x0 + i * w + .22, y - .22, y + .3, F, F + 9.5, beam)
        for zz, t in ((3.5, .34), (5.2, .4), (height + 2.6, .6)):
            B.box(g, x0 - 8, 72 - x0, y - .12, y + .3, F + zz, F + zz + t, beam)
        if cloth:
            for i in range(1, bays, 2):
                x = x0 + i * w
                g.quad([(x - .6, y - .27, F + 1.5), (x + .6, y - .27, F + 1.5), (x + .6, y - .27, F + 5.0), (x - .6, y - .27, F + 5.0)],
                       [(0, 0), (1, 0), (1, 1), (0, 1)], cloth)
        self.props += []
        return self

    def rock(self, floor="ar_rock", wall="ar_cliff", y=44., height=9., depth=2.4, s=5.):
        """a cave: an uneven floor and a folded rock face across the back"""
        self.land(floor, rise=.7, back=y + 2, s=s, wave=.12)
        nx, nz, g = 92, 14, self.g
        xs, zs = np.linspace(-14, 78, nx + 1), np.linspace(-.4, height, nz + 1)
        P = lambda i, k: (xs[i], y + .34 * zs[k] + 1.1 * sin(xs[i] * .33 + zs[k] * .25) + .5 * sin(xs[i] * .8 - zs[k] * .4), F + zs[k])   # (leans back: no face looks down)
        for i in range(nx):
            for k in range(nz):
                q = [(i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1)]
                g.quad([P(*t) for t in q], [(xs[a] / 4., zs[b] / 4.) for a, b in q], wall)
        warm = "clay" in wall                                               # real boulders and buttresses stand out of it
        for i in range(8):
            self.put("scorp2_r_%s_%s" % ("warm" if warm else "cool", "lion_west_road_rock_folds" if i % 2 else "rokugan_cliff_fold_buttress"),
                     8 + i * 6.9 + self.rng.uniform(-1, 1), y + 1.6, self.rng.uniform(1.2, 1.7), self.rng.uniform(0, 6.28), -.6)
        return self

    def sea(self, y=41., z=-.1, far=170.):
        from export_coast import Geometry
        w = Geometry()
        for x0 in range(-70, 134, 17):
            for y0 in np.arange(y, far, 14.):
                q = [(x0, y0), (x0 + 17, y0), (x0 + 17, y0 + 14), (x0, y0 + 14)]
                w.quad([(a, b, z) for a, b in q], [(a / 14., b / 14.) for a, b in q], "ar_sea")
        self.water = w
        return self

    def deck(self, plank="ar_deck", rail="wood", y=(22.5, 40.), sail="white", gunwale=1.0, trim="crimson"):
        """a ship from the side: planked deck, rail, mast, sails, sea beyond"""
        g = self.g
        B.ground(g, 2, 62, 8, y[1], plank, F, 4., 8.)
        B.box(g, 2, 62, y[1], y[1] + .5, -2.2, F + .3, rail)
        for x in np.arange(3, 62, 2.4):
            B.box(g, x - .1, x + .1, y[1] + .1, y[1] + .3, F + .3, F + gunwale, rail)
        B.box(g, 2, 62, y[1] + .02, y[1] + .38, F + gunwale, F + gunwale + .18, trim)
        for x, hh in ((23.2, 15.), (42.6, 13.)):
            B.lathe(g, [(.36, 0), (.26, hh)], "dark", 12, (x, y[1] - 2.2, F))
            B.lathe(g, [(.44, 0), (.44, .5)], "gold", 12, (x, y[1] - 2.2, F + 1.2))
            B.lathe(g, [(.12, -5.2), (.12, 5.2)], "wood", 8, (x, y[1] - 2.0, F + 9.5), "x")
            for k in range(4):                                              # (battened sail, bellied a little)
                z0, z1 = F + 4.0 + k * 1.4, F + 5.4 + k * 1.4
                for i in range(6):
                    u0, u1 = x - 4.8 + i * 1.6, x - 3.2 + i * 1.6
                    by = lambda u, t: y[1] - 1.7 + .9 * cos((u - x) / 5.2 * pi / 2) * sin((t - F - 3.6) / 6.6 * pi)
                    q = [(u0, by(u0, z0), z0), (u1, by(u1, z0), z0), (u1, by(u1, z1), z1), (u0, by(u0, z1), z1)]
                    g.quad(q, [(0, 0), (1, 0), (1, 1), (0, 1)], sail)
                    g.quad([(a, b + .02, c) for a, b, c in q[::-1]], [(0, 0), (1, 0), (1, 1), (0, 1)], sail)
                B.box(g, x - 5, x + 5, y[1] - 1.75, y[1] - 1.6, z0 - .05, z0 + .05, "dark")
        for x in np.arange(9, 58, 9.):                                      # shrouds
            B.box(g, x - .02, x + .02, y[1] + .1, y[1] + .14, F + 1., F + 7.5, "straw")
        return self.sea(y[1] + 1., -2.0)

    def crystals(self, x, y, m="jade", s=1., n=7, glow=None):
        """a cluster of six-sided crystals growing out of the floor"""
        z = self.h(x, y) - .1
        for i in range(n):
            a, d = i * 2.4, (0 if i == 0 else self.rng.uniform(.35, .95)) * s
            h, w = s * (2.4 if i == 0 else self.rng.uniform(.7, 1.7)), s * self.rng.uniform(.16, .27)
            B.lathe(self.g, [(w, 0), (w * 1.12, h * .66), (.01, h)], m, 6, (x + d * cos(a), y + d * sin(a) * .7, z))
        if glow:
            self.pools.append([round(x, 2), round(z + 1.4, 2), round(y - 1.2, 2), 5.4, 8., glow])
        return self

    def fence(self, y=38.4, x0=6., x1=58., h=1.0, m="wood", rail="wood", gap=None):
        for x in np.arange(x0, x1, 2.2):
            if gap and gap[0] < x < gap[1]:
                continue
            z = self.h(x, y)
            B.box(self.g, x - .09, x + .09, y - .09, y + .09, z - .2, z + h, m)
            for t in (.45, .82):
                B.box(self.g, x, x + 2.2, y - .05, y + .05, z + h * t - .06, z + h * t + .06, rail)
        return self


# --------------------------------------------------------------------------------------------------- pictures
def pictures():
    T = B.tint
    B.save("ar_meadow", T(41, (92, 172, 58), (150, 212, 82), 12, 512, 6))
    B.save("ar_moss", T(42, (52, 134, 62), (104, 186, 84), 12, 512, 6))
    B.save("ar_autumn", T(43, (196, 142, 52), (238, 190, 84), 12, 512, 7))
    B.save("ar_leaves", T(44, (206, 84, 34), (246, 158, 48), 22, 512, 12))
    B.save("ar_sand", T(45, (238, 206, 142), (255, 234, 186), 8, 512, 4))
    B.save("ar_wet", T(46, (190, 160, 112), (222, 194, 146), 8, 512, 4))
    B.save("ar_court", T(47, (226, 210, 178), (248, 238, 214), 10, 512, 5))
    B.save("ar_rock", T(48, (108, 118, 150), (164, 176, 204), 8, 512, 6))
    B.save("ar_cliff", T(49, (76, 86, 128), (150, 164, 204), 7, 512, 7))
    B.save("ar_clay", T(50, (160, 92, 62), (212, 142, 96), 8, 512, 6))
    B.save("ar_claycliff", T(51, (120, 64, 50), (198, 122, 84), 7, 512, 7))
    B.save("ar_taint", T(52, (96, 60, 112), (156, 104, 160), 9, 512, 7))
    for k, lo, hi in (("blue", (44, 110, 190), (66, 138, 216)), ("red", (170, 34, 48), (198, 52, 64)), ("purple", (104, 50, 160), (130, 72, 188))):
        B.save("ar_rug_" + k, T(64, lo, hi, 20, 512, 9))
    B.save("ar_ash", T(59, (112, 78, 92), (170, 122, 130), 9, 512, 8))
    B.save("ar_bone", T(65, (226, 210, 170), (252, 242, 212), 8, 256, 6))
    B.save("ar_tar", T(66, (24, 12, 44), (112, 52, 170), 4, 512, 3))
    B.save("ar_blood", T(60, (176, 62, 58), (222, 112, 84), 9, 512, 8))
    B.save("ar_basalt", T(61, (74, 66, 92), (126, 112, 142), 9, 512, 8))
    B.save("ar_ember", T(62, (198, 74, 36), (255, 152, 58), 10, 512, 10))
    B.save("ar_jadecliff", T(63, (46, 112, 104), (112, 206, 170), 7, 512, 7))
    B.save("ar_storm", T(53, (112, 146, 82), (170, 196, 110), 12, 512, 7))
    B.save("ar_glass", T(54, (58, 66, 130), (120, 128, 214), 6, 512, 5))
    B.save("ar_nebula", T(58, (120, 70, 180), (214, 130, 226), 6, 512, 5))
    n, yy = B.cloud(55, 512, 6), np.mgrid[0:512, 0:512][0]
    crest = np.clip(np.sin(yy * 2 * pi / 64 + n * 7) - .72, 0, 1)[..., None] * 3
    B.save("ar_sea", np.array((34, 126, 190)) * (.82 + .3 * n[..., None]) + np.array((120, 110, 70)) * crest)
    im = np.zeros((512, 512, 3))
    for i in range(8):                                                      # deck planks along x
        im[i * 64:(i + 1) * 64] = np.transpose(np.clip(B.wood(60 + i, (208, 142, 84), 512), 0, 255), (1, 0, 2))[i * 64:(i + 1) * 64] * (.93 + .14 * ((i * 5) % 8) / 8)
        im[i * 64:i * 64 + 3] *= .5
        im[i * 64:(i + 1) * 64, (i * 197) % 512:(i * 197) % 512 + 3] *= .55
    B.save("ar_deck", im)
    im = im * np.array((.78, .66, .62)) + np.array((26, 8, 4))
    B.save("ar_floor", im)
    for key, back, bar in (("shoji", (255, 247, 222), (112, 62, 36)), ("blue", (196, 226, 255), (48, 60, 110)), ("night", (255, 226, 150), (70, 40, 44))):
        s = Image.new("RGB", (256, 512), back)
        d = ImageDraw.Draw(s)
        for i in range(5):
            d.rectangle((i * 62 - 1, 0, i * 62 + 5, 512), fill=bar)
        for i in range(9):
            d.rectangle((0, i * 50, 256, i * 50 + 5), fill=bar)
        d.rectangle((0, 408, 256, 512), fill=tuple(int(c * 1.25) for c in bar))
        d.rectangle((0, 0, 255, 511), outline=bar, width=12)
        B.save("ar_" + key, s)
    s = Image.new("RGB", (256, 64), (250, 236, 196))
    d = ImageDraw.Draw(s)
    for i in range(0, 256, 16):
        d.rectangle((i, 0, i + 5, 64), fill=(104, 56, 34))
    d.rectangle((0, 0, 255, 63), outline=(104, 56, 34), width=6)
    B.save("ar_lattice", s)
    s = Image.new("RGB", (512, 512), (120, 126, 140))                       # pale square flags
    d, rng = ImageDraw.Draw(s), np.random.default_rng(56)
    for i in range(4):
        for j in range(4):
            c = int(rng.integers(-10, 12))
            d.rounded_rectangle((i * 128 + 3, j * 128 + 3, i * 128 + 125, j * 128 + 125), 7, fill=(206 + c, 208 + c, 214 + c))
    B.save("ar_flags", np.asarray(s, float) * (.9 + .18 * B.cloud(57, 512, 16)[..., None]))
    for k, c in {"crane": (92, 176, 232), "dragon": (46, 150, 96), "phoenix": (240, 130, 34), "scorpion": (150, 24, 52), "mantis": (24, 150, 140)}.items():
        B.save("cloth_" + k, B.cloth(c, None, trim=(255, 226, 140)))


# --------------------------------------------------------------------------------------------------- the arenas
def arenas():
    """map -> Arena, made on demand"""
    A = {}

    def arena(mid, light=DAY, sky=None, shift=.13):
        PLAN[mid] = (light, sky or (mid if (PROJECT / ("resource/mapbg/%s.webp" % mid)).exists() else "M800"), shift)

        def deco(f):
            A[mid] = lambda: (lambda q: (f(q), q)[1])(Arena(mid, light))
            return f
        return deco

    @arena("M800")
    def _(a):                                                               # a meadow road
        a.land("ar_meadow").patches("ar_moss").path("track").grove("green", 15).low("green", 46).front("green")
        a.put("snow_pass_way_shrine", 43, 41, 1.3, pi).put("scorp2_m_kensu_field_jizo", 21, 39.4, 1.3, pi)

    @arena("M804", shift=.13)
    def _(a):                                                               # the quarry road
        a.land("ar_clay", rise=2.2).patches("track").path("ar_sand").grove("green", 9, (48, 58))
        for x, y, s in ((14, 43, 1.1), (25, 47, 1.3), (39, 46, 1.2), (50, 43, 1.1)):
            a.put("scorp2_r_warm_quarry_cut_rock", x, y, s, a.rng.uniform(0, 6))
        a.put("lion_pass_fractured_crag", 31, 53, 1.1, .4).put("scorp2_m_iuchi_mine_cart", 40, 38.6, 1.2, .6).low("rock", 14, (12, 52, 37.5, 42)).front("green", 8)

    @arena("M806", shift=.13)
    def _(a):                                                               # the corrupted glade
        a.land("ar_taint").patches("ar_moss", 20).path("track", 30.2, 34.4).grove("dead", 14, (42, 54), s=(1.2, 1.9)).grove("cedar", 9, (53, 58))
        a.low("taint", 26).front("taint", 7, (.5, .8)).put("scorp2_m_shadowlands_ruined_shrine", 42, 40.5, 1.6, pi)
        for x in (20, 37):
            a.lamp("tortoise_cave_pool_lamp", x, 39.5, 1.3, 1.2, -1147486977)

    @arena("M807", light=NIGHT, sky="stars", shift=0)
    def _(a):                                                               # the starfield, inside the Body of Damned Time
        a.land("ar_glass", rise=.4, back=52).patches("ar_nebula", 22, (1., 3.))
        for i in range(12):
            a.put("shadowlands_shards", 6 + i * 4.6 + a.rng.uniform(-1, 1), a.rng.uniform(40, 50), a.rng.uniform(1.1, 2.4), a.rng.uniform(0, 6))
        for x in (16, 27, 38, 49):
            a.lamp("snake_den_calcite_cluster", x, 40.5, 1.1, 1.2, 0x9ab4ffff - (1 << 32))

    @arena("M809", sky="m826_clear_crane_horizon", shift=0)
    def _(a):                                                               # the Orochi's water, from a wide boat
        a.deck(sail="cloth_crane", trim="cloth_crane")
        for x in (24, 41):
            a.put("historic_ship_chest", x, 38.6, 1.4)
        a.put("tortoise_prop_cargo", 32.5, 38.4, .8, 0)

    @arena("M820", sky="M820")
    def _(a):                                                               # the Kakita Academy's yard
        a.land("ar_court", rise=.3).patches("ar_sand", 14).wall(50, cloth="cloth_crane").grove("cherry", 9, (43, 48), s=(1.1, 1.5), gap=(26, 38))
        a.put("scorp2_b_crane_hiruto_courtyard_hall", 32, 46.5, 1.35, pi).low("camellia", 18, (12, 52, 39.5, 42.5))
        for x in (24.5, 39.5):
            a.put("court_stone_lantern", x, 39.5, 1.2)

    @arena("M823")
    def _(a):                                                               # Goroso's yard
        a.land("ar_court", rise=.2).patches("track", 18).wall(47, cloth="cloth_scorpion").grove("autumn", 5, (44, 46), gap=(24, 40))
        a.put("hoshi_arms_display", 24, 42, 1.4, pi).put("scorp2_m_kaiu_straw_target", 40, 41.5, 1.5, pi).put("scorp2_m_kaiu_straw_target", 43, 42.5, 1.5, pi)
        a.put("shinomen_watch_drum", 30, 43, 1.6, pi).low("green", 14, (12, 52, 41, 45))

    @arena("M824", light=CAVE)
    def _(a):                                                               # Goroso's cells
        g = a.g
        B.ground(g, -14, 78, 8, 43, "ar_flags", F, 4., 6.)
        B.box(g, -14, 78, 43, 44, F, F + 9, "stone", s=5.)
        for i in range(9):                                                  # barred doors between stone piers
            x = 32 - 18.9 + i * 4.2
            B.box(g, x - .5, x + .5, 42.3, 43, F, F + 9, "stone", s=5.)
            B.box(g, x + .5, x + 3.7, 42.9, 43, F, F + 3.4, "black")
            for k in range(7):
                B.box(g, x + .72 + k * .46, x + .84 + k * .46, 42.6, 42.72, F, F + 3.4, "wood")
            for zz in (.7, 2.1, 3.3):
                B.box(g, x + .5, x + 3.7, 42.55, 42.77, F + zz, F + zz + .16, "dark")
        for x in (19.4, 27.8, 36.2, 44.6):
            a.lamp("court_brazier", x, 41.4, 1.4, 1.3, None, 5.4, 7.)
        a.put("hida_cell_cedar_bench", 24, 41.6, 1.3).put("cakon_staved_barrel", 40.6, 41.8, 1.4).put("cakon_staved_barrel", 41.6, 41.4, 1.2)

    @arena("M827", sky="m826_clear_crane_horizon", shift=0)
    def _(a):                                                               # a ship's deck
        a.deck()
        a.put("tortoise_prop_cargo", 32, 38.4, .85).put("cakon_staved_barrel", 25.4, 38.6, 1.4).put("cakon_staved_barrel", 26.5, 38.3, 1.3)
        a.put("tortoise_prop_rope", 39, 38.5, 1.2).put("smooth_coast_salt_crate", 40.6, 38.6, 1.7).put("smooth_coast_salt_crate", 41.6, 38.4, 1.5, .5)

    @arena("M830", light=NIGHT, sky="storm", shift=0)
    def _(a):                                                               # the deck in the storm
        a.deck(sail="cloth_mantis", trim="cloth_mantis")
        a.put("tortoise_prop_cargo", 31, 38.4, .85)
        for x in (22, 42):
            a.lamp("tortoise_prop_lantern", x, 38.4, 1.4, 1.5, None, 5., 6.)

    @arena("M831", light=HALL)
    def _(a):                                                               # the archives: shelves to the ceiling
        a.hall("ar_floor", None, None, y=43.4)
        for i in range(9):
            x = 32 - 16.8 + i * 4.2
            for zz in range(5):                                             # full shelves in every bay
                B.box(a.g, x - 1.8, x + 1.8, 42.5, 43.4, F + .1 + zz * .78, F + .2 + zz * .78, "wood")
                k = 0.
                while k < 3.4:
                    w = float(a.rng.uniform(.16, .42))
                    B.box(a.g, x - 1.75 + k, x - 1.75 + k + w - .03, 42.6, 43.3, F + .2 + zz * .78, F + .2 + zz * .78 + float(a.rng.uniform(.34, .6)),
                          ["cloth_crane", "crimson", "gold", "paper", "cloth_dragon", "paper"][int(a.rng.integers(6))])
                    k += w
        for x in (21.5, 29.9, 38.3, 46.7):
            a.lamp("hoshi_andon", x - 2.1 + 2.1, 41.3, 1.8, 1.0, None, 4.6, 4.5)
        a.put("castle_council_table", 26, 40.6, 1.5).put("castle_scroll_stack", 26, 40.6, 1.4, 0, .74).put("castle_kitsuki_archive", 34.2, 41.4, 1.4, pi)

    @arena("M832")
    def _(a):                                                               # the dueling ground
        a.land("ar_court", rise=.5).patches("ar_sand", 12).grove("cherry", 12, (46, 56), s=(1.2, 1.6))
        a.fence(40, 10, 54, 1.1, "white", "crimson")
        for x in (17, 24.5, 39.5, 47):
            B.banner(a.g, x, 41.5, F + 1.4, 2.8, "cloth_white" if x in (17, 47) else "cloth_red", 1.1)
        a.low("camellia", 22, (12, 52, 41, 44))

    @arena("M833", light=NIGHT, sky="stars", shift=0)
    def _(a):                                                               # the Magonojo at night
        a.land("ar_moss", rise=.4).patches("ar_meadow", 14).path("ar_flags", 30, 35).wall(48, cloth="cloth_lion")
        a.put("scorp2_b_lion_hiruto_courtyard_hall", 32, 44.6, 1.3, pi).grove("cedar", 8, (43, 46.5), gap=(24, 40), s=(1., 1.3))
        for x in (20, 26.5, 37.5, 44):
            a.lamp("court_stone_lantern", x, 38.8, 1.2, 1.4, None, 5., 6.)

    @arena("M834", sky="M820")
    def _(a):                                                               # Lord Hiruto's castle, the forecourt
        a.land("ar_flags", rise=.0, back=48, s=5.).wall(48, 5., cloth="cloth_unicorn")
        a.put("scorp2_b_unicorn_hiruto_courtyard_hall", 32, 44.4, 1.45, pi).grove("green", 6, (43, 46), gap=(24, 40), s=(1., 1.2))
        for x in (22, 26, 38, 42):
            a.put("court_stone_lantern", x, 39.2, 1.3)
        a.low("camellia", 14, (12, 52, 41, 43))

    @arena("M835")
    def _(a):                                                               # the shrine road
        a.land("ar_meadow").patches("ar_moss", 26).path("track").grove("cedar", 13, (45, 57), gap=(28, 36))
        a.put("isawa_torii_vermilion_fitted", 32, 41, 1.05, 0).put("green_ronin_village_hokora", 32, 52, 1.3, pi)
        for x in (25, 39):
            a.lamp("court_stone_lantern", x, 39, 1.2, 1.4)
        a.low("green", 40).front("green")

    @arena("M836", light=HALL)
    def _(a):                                                               # Lord Hiruto's hall
        a.hall("tatami", "shoji", "cloth_unicorn", carpet="lacquer")
        for x in (19.4, 27.8, 36.2, 44.6):
            a.lamp("scorp2_m_kamen_temple_andon", x, 41.2, 1.5, 1.2, None, 4.4, 4.)
        a.put("wkeep_prop_armor", 24, 41.8, 1.4, pi).put("wkeep_prop_armor", 40, 41.8, 1.4, pi).put("castle_sword_rest", 32, 41.6, 1.7, pi)

    @arena("M838", light=HALL)
    def _(a):                                                               # a dojo
        a.hall("ar_deck", "shoji", "cloth_white", s=3.)
        for x in (22, 25, 39, 42):
            a.put("scorp2_m_kaiu_straw_target" if x in (22, 42) else "castle_lion_makiwara", x, 41.6, 1.4, pi)
        a.put("hoshi_arms_display", 32, 42, 1.4, pi).put("scorp2_v_castle_sword_rest", 28.6, 41.6, 1.6, pi).put("scorp2_v_castle_sword_rest", 35.4, 41.6, 1.6, pi)

    @arena("M839", light=HALL)
    def _(a):                                                               # the South Dojo at night
        a.hall("ar_floor", "night", "cloth_lion", s=3.)
        for x in (19.4, 27.8, 36.2, 44.6):
            a.lamp("hoshi_andon", x, 41.3, 1.9, 1.1, None, 5., 5.5)
        a.put("castle_lion_makiwara", 23.6, 41.6, 1.5, pi).put("castle_lion_makiwara", 40.4, 41.6, 1.5, pi).put("hoshi_arms_display", 32, 42, 1.4, pi)

    @arena("M842", light=DUSK, sky="M842", shift=.13)
    def _(a):                                                               # the ford at dawn
        a.land("ar_sand", rise=.0, back=41).patches("ar_wet", 22, box=(8, 56, 20, 40)).sea(40.6, .34, 60.)
        a.h = lambda x, y: F if y < 41 else .3
        a.low("reed", 40, (10, 54, 39.4, 42), (1., 1.6)).low("rock", 9, (12, 52, 39, 44), (.8, 1.2)).front("reed", 8)
        a.h = lambda x, y: F + .4
        B.ground(a.g, -30, 94, 59, 76, "ar_meadow", F + .4, 5., 8.)
        a.grove("green", 16, (60, 70), (-6, 70), (1.3, 1.9)).put("tortoise_prop_sampan", 43, 45, 1.3, .3, -.35)

    @arena("M843", light=HALL)
    def _(a):                                                               # the west tower of Hiruto's castle
        a.hall("ar_floor", "blue", "cloth_unicorn", s=3.)
        a.put("hoshi_arms_display", 24, 41.9, 1.5, pi).put("kaiu_garrison_armor_tree", 28, 41.8, 1.4, pi).put("kaiu_garrison_armor_tree", 36, 41.8, 1.4, pi)
        for x in (21.5, 42.5):
            a.lamp("court_brazier", x, 41, 1.4, 1.3, None, 5.4, 7.)
        a.put("cakon_staved_barrel", 39.4, 41.7, 1.5).put("scorp2_m_hoshi_arms_bundle", 40.6, 41.4, 1.6)

    @arena("M845", light=DUSK, sky="M854")
    def _(a):                                                               # the traitor's torii, in snow
        a.land("snow", rise=2.0).path("ar_court", 30, 34.6).grove("snow", 14, (45, 57), gap=(27, 37))
        a.put("isawa_torii_ancient_cedar_fitted", 32, 40.8, 1.15).low("snow", 24)
        for x in (24.6, 39.4):
            a.lamp("treaty_snow_lantern", x, 39, 1.4, 1.4, None, 5., 6.)

    @arena("M847", light=CAVE)
    def _(a):                                                               # the cellar under the house
        g = a.g
        B.ground(g, -14, 78, 8, 43, "ar_flags", F, 4., 6.)
        B.box(g, -14, 78, 43, 44, F, F + 9, "stone", s=4.)
        for x in np.arange(11, 55, 6.):
            B.box(g, x - .3, x + .3, 42.4, 43, F, F + 9, "dark")
        B.box(g, -14, 78, 42.3, 43, F + 5., F + 5.5, "dark")
        for i in range(12):
            x = 14 + i * 3.2
            a.put(["scorp2_m_autumn_yotomo_storage_vat", "cakon_staved_barrel", "hoshi_storehouse_rack", "hoshi_storage_jar", "scorp2_m_hoshi_rice_bale", "castle_lacquer_supply_chest"][i % 6],
                  x, 41.6, [1.7, 1.5, 1.2, 1.7, 1.5, 1.6][i % 6], a.rng.uniform(-.3, .3))
        for x in (20, 32, 44):
            a.lamp("hoshi_andon", x + 1.4, 40.4, 1.9, 1.1, None, 5.6, 7.)

    def shore(a, light_wreck=False):
        a.land("ar_sand", rise=.0, back=41).patches("ar_wet", 20, box=(8, 56, 22, 40.5)).sea(40.6, .36)
        a.h = lambda x, y: F if y < 41 else .2

    @arena("M852", light=DUSK, sky="M828", shift=.05)
    def _(a):                                                               # Tortoise beach at dusk
        shore(a)
        a.put("tortoise_prop_sampan", 25, 39.4, 1.3, .25).put("tortoise_prop_net", 40, 39, 1.5, .2).low("rock", 10, (12, 52, 39.6, 44), (.9, 1.6)).low("reed", 14, (8, 22, 39, 41))
        a.lamp("tortoise_prop_lantern", 37, 39, 1.4, 1.5).front("reed", 5)

    @arena("M853", sky="m826_clear_crane_horizon", shift=0)
    def _(a):                                                               # the Tortoise cove
        shore(a)
        for x, y, s in ((9, 44, 1.5), (54, 44, 1.5), (17, 52, 1.6), (47, 54, 1.7)):
            a.put("scorp2_r_warm_lion_west_road_rock_folds", x, y, s, a.rng.uniform(0, 6), -.8)
        a.put("tortoise_prop_sampan", 39, 39.6, 1.3, -.2).put("tortoise_prop_cargo", 25, 39.5, .8).low("rock", 9, (14, 50, 39.5, 43)).front("reed", 5)
        a.put("coast_pine", 13, 39, 1.5).put("coast_pine", 51, 39, 1.5, 2)

    @arena("M855", sky="M854")
    def _(a):                                                               # the Izumida snow
        a.land("snow", rise=2.4).path("ar_court", 29.8, 35).grove("snow", 17, (43, 57)).low("snow", 26)
        a.put("akodo_winter_pass_barbican", 43, 44, 1.2, pi).put("snow_pass_way_shrine", 22, 39.6, 1.5, pi)
        a.lamp("treaty_snow_lantern", 27, 39, 1.3, 1.3).lamp("treaty_snow_lantern", 37, 39, 1.3, 1.3)

    @arena("M856", sky="m826_clear_crane_horizon", shift=0)
    def _(a):                                                               # the parley ship
        a.deck(sail="cloth_white", trim="gold")
        B.box(a.g, 24, 40, 27.6, 36.4, F, F + .02, "lacquer", s=4.)
        a.put("castle_council_table", 32, 38.4, 1.7).put("hoshi_tea_mat", 30, 38.4, 1.2).put("hoshi_tea_mat", 34, 38.4, 1.2)
        for x in (23, 41):
            B.banner(a.g, x, 38.8, F + 1.4, 2.8, "cloth_crane" if x == 23 else "cloth_mantis", 1.1)

    @arena("M857")
    def _(a):                                                               # the land front
        a.land("ar_storm").patches("track", 24).path("track", 29, 36)
        for x, y in ((13, 45), (22, 48), (42, 47), (51, 44)):
            a.put("quarry_tent", x, y, 1.5, pi)
        a.fence(40.5, 9, 55, 1.3, "dark", "wood", gap=(28, 36)).grove("green", 9, (53, 58)).low("green", 24)
        for x in (18, 26, 38, 46):
            B.banner(a.g, x, 42, a.h(x, 42) + 1.6, 2.6, "cloth_crab" if x < 32 else "cloth_red", 1.1)
        a.lamp("court_brazier", 30, 40, 1.3, 1.2)

    @arena("M858", sky="m826_clear_crane_horizon", shift=0)
    def _(a):                                                               # the lighthouse peninsula
        a.land("ar_meadow", rise=.0, back=41).patches("ar_sand", 22, box=(8, 56, 22, 40)).sea(41, -.6)
        a.h = lambda x, y: F
        g = a.g                                                             # the light itself, white with a red lantern room
        a.put("scorp2_r_cool_lion_west_road_rock_folds", 50, 50, 1.4, .5, -2.2)
        B.lathe(g, [(2.0, 0), (1.45, 8.5)], "white", 20, (39.5, 46.5, F - .6))
        B.lathe(g, [(1.75, 0), (1.62, 1.2)], "crimson", 20, (39.5, 46.5, F + 2.6))
        B.lathe(g, [(1.9, 0), (1.9, .25)], "dark", 20, (39.5, 46.5, F + 7.9))
        a.fence(40.2, 6, 58, 1.0, "white", "white").low("green", 34, (10, 54, 37.5, 40)).low("rock", 8, (12, 52, 38.4, 40)).put("coast_pine", 18, 39.4, 1.6).front("green", 8)

    @arena("M860", sky="m826_clear_crane_horizon", shift=0)
    def _(a):                                                               # the gaijin flagship
        a.deck(plank="ar_floor", sail="white", trim="gold", gunwale=1.3)
        for x in (22, 27, 37, 42):
            a.put("historic_deck_cannon", x, 38.7, 1.6, 0)
        a.put("historic_ship_chest", 32, 38.6, 1.8).put("cakon_staved_barrel", 30.2, 38.6, 1.4)

    @arena("M891", sky="M854")
    def _(a):                                                               # the north road checkpoint
        a.land("snow", rise=1.8).path("ar_court", 29.4, 35.4).grove("snow", 13, (47, 57), gap=(27, 37))
        a.put("shinomen_gate_open_joinery", 32, 45, 1.0, pi).fence(42, 8, 56, 1.5, "dark", "wood", gap=(27.5, 36))
        a.put("wall_watch_board", 38.4, 39.4, 1.5, pi).low("snow", 16)
        for x in (25.6, 40.6):
            a.lamp("court_brazier", x, 39.4, 1.3, 1.2, None, 5., 6.)

    @arena("M892", sky="M844")
    def _(a):                                                               # the mountain snow
        a.land("snow", rise=3.0, wave=.8).patches("ring_air", 16)
        for x, y, s in ((12, 47, 1.5), (52, 46, 1.4), (27, 55, 1.8), (41, 54, 1.7)):
            a.put("scorp2_r_cool_rokugan_cliff_fold_buttress" if y > 50 else "scorp2_r_cool_lion_west_road_rock_folds", x, y, s, a.rng.uniform(0, 6), -.6)
        a.grove("snow", 12, (42, 50)).low("snow", 22).low(["scorp2_r_cool_quarry_cut_rock"], 4, (14, 50, 39, 42), (.4, .6))

    @arena("M893", light=HALL)
    def _(a):                                                               # the basin hall of the Castle of the White Snow
        a.hall("ar_flags", "blue", "cloth_crane", s=4.)
        a.put("phoenix_east_basin", 32, 41, 2.2)
        for x in (19.4, 27.8, 36.2, 44.6):
            a.lamp("treaty_snow_lantern", x, 41, 1.4, 1.4, 0xbfe0ffff - (1 << 32), 5., 6.)
        a.put("zumiki_ice_cave_crystal_curtain", 24, 41.8, 1.2).put("zumiki_ice_cave_crystal_curtain", 40, 41.8, 1.2, .4)

    @arena("M897", light=DUSK, sky="storm", shift=0)
    def _(a):                                                               # the Plains of Thunder
        a.land("ar_storm", rise=1.4).patches("ar_autumn", 26).path("track", 29.8, 34.8)
        for x, y, s in ((15, 46, 1.6), (47, 45, 1.5), (30, 52, 1.9)):
            a.put("thunder_prop_lightning", x, y, s, a.rng.uniform(0, 6))
        a.grove(["thunder_prop_juniper", "thunder_prop_ancient", "thunder_prop_pine"], 11, (46, 57)).low(["thunder_prop_reed", "wind_grass", "thunder_prop_rubble"], 40).front(["thunder_prop_reed", "wind_grass"], 12)
        a.put("thunder_prop_waystone", 39.5, 39.6, 1.5, pi)

    @arena("M898")
    def _(a):                                                               # the stockade of Osano-Wo
        a.land("ar_storm", rise=.2).patches("track", 24)
        for x in np.arange(6, 58, 1.0):                                     # a log palisade
            h = 4.4 + float(a.rng.uniform(-.3, .3))
            B.lathe(a.g, [(.5, 0), (.48, h), (.01, h + .7)], "wood" if int(x) % 3 else "dark", 8, (x, 46.5, F))
        B.box(a.g, 6, 58, 45.85, 46.0, F + 1.3, F + 1.6, "straw")
        B.box(a.g, 6, 58, 45.85, 46.0, F + 3.4, F + 3.7, "straw")
        a.put("thunder_prop_drum", 32, 43, 1.7, pi).put("hoshi_arms_display", 25, 43.4, 1.4, pi).put("thunder_prop_supplies", 39, 43, 1.5).low("green", 22, (10, 54, 41, 45))
        for x in (20, 44):
            B.banner(a.g, x, 44, F + 1.6, 2.8, "cloth_mantis", 1.2)
            a.lamp("court_brazier", x + 2.4, 41.6, 1.4, 1.3, None, 5., 6.)

    @arena("M899")
    def _(a):                                                               # the Shinomen Mori
        a.land("ar_moss", rise=1.8).patches("ar_meadow", 26).path("ar_clay", 30, 34.4)
        a.grove("cedar", 15, (43, 49), s=(1.2, 1.7)).grove("cedar", 15, (51, 58), s=(1.5, 2.1)).low(["smi_prop_bracken", "wind_grass", "smi_prop_bracken", "coast_flowers"], 46)
        a.put("smi_prop_carved", 42, 43, 1.1, pi).put("cloak_moss_root_stone", 22, 39.4, 1.3).front(["smi_prop_bracken"], 9)
    # ---- the block-built arenas (flat walls, checkered floors), second set
    def road(a, wood, low, ground="ar_meadow", spots="ar_moss", way="track", n=15, gap=None, rise=1.6, **k):
        a.land(ground, rise=rise, **k).patches(spots).path(way).grove(wood, n, gap=gap).low(low, 40).front([n for n in low if "stones" not in n] if isinstance(low, list) else low, 11)
        return a

    def mine(a, floor, wall, lamp="tortoise_cave_pool_lamp", at=(20, 28, 36, 44), colour=None):
        a.rock(floor, wall)
        for x in at:
            a.lamp(lamp, x, 40.4, 1.4, 1.4, colour, 6., 8.)
        return a

    def lava(a, wall=True):
        a.land("ar_basalt", rise=.0, back=40.6).patches("ar_ember", 20, box=(8, 56, 21, 39.5)).sea(39.6, .28, 60.)
        a.sea_mode = "lava"
        a.h = lambda x, y: F if y < 40 else .2
        for x, y, s, n in ((13, 43, 2.2, "basalt_organ"), (22, 45, 2.6, "basalt_spires"), (31, 48, 3.2, "basalt_organ"), (42, 45, 2.5, "basalt_spires"), (51, 43, 2.3, "basalt_organ")):
            a.put(n, x, y, s, a.rng.uniform(0, 6))
        for x in (17, 26, 38, 47):
            a.put("volcano_cave_crusted_lava_bank", x, 39.8, 1.6, a.rng.uniform(-.4, .4))
            a.pools.append([x + 2., 1.4, 40.4, 7., 9., 0xff8a30ff - (1 << 32)])
        return a

    @arena("M808", light=HALL)
    def _(a):                                                               # Shiro Hiruma, the lord's hall
        a.hall("ar_floor", "shoji", "cloth_crab", carpet="ar_rug_blue", s=3.)
        for x in (19.4, 27.8, 36.2, 44.6):
            a.lamp("court_brazier", x, 41, 1.4, 1.3, None, 5.4, 6.)
        a.put("wkeep_prop_armor", 24, 41.8, 1.5, pi).put("wkeep_prop_armor", 40, 41.8, 1.5, pi).put("hoshi_arms_display", 32, 42, 1.5, pi)

    @arena("M811")
    def _(a):                                                               # the coast road
        a.land("ar_meadow", rise=.0, back=41).patches("ar_sand", 22, box=(8, 56, 20, 40)).path("track").sea(41, .1)
        a.h = lambda x, y: F if y < 41 else 0.
        for x, y, s in ((12, 39.2, 1.7), (18, 39.8, 1.4), (46, 39.6, 1.5), (52, 39, 1.8)):
            a.put("coast_pine", x, y, s, a.rng.uniform(0, 6))
        a.put("scorp2_r_warm_lion_west_road_rock_folds", 53, 50, 1.6, 1., -1.4).put("tortoise_prop_sampan", 27, 46, 1.4, .3, .1)
        a.fence(40, 20, 45, .9, "wood", "straw").low("green", 34, (10, 54, 37, 39.6)).low("rock", 7, (12, 52, 40.4, 43)).front("green", 10)

    @arena("M812")
    def _(a):                                                               # the old quarry
        a.rock("ar_sand", "ar_claycliff", y=46., height=7.).patches("ar_clay", 24)
        for x, y, s in ((14, 42, 1.2), (27, 43.4, 1.3), (47, 42.4, 1.2)):
            a.put("scorp2_r_warm_quarry_cut_rock", x, y, s, a.rng.uniform(0, 6))
        a.put("quarry_tent", 22, 42, 1.5, pi).put("scorp2_m_iuchi_mine_cart", 38, 40, 1.4, .5).lamp("court_brazier", 33, 40.6, 1.3, 1.2).low("rock", 9, (12, 52, 39.5, 42)).front("green", 6)

    @arena("M816", light=HALL)
    def _(a):                                                               # a castle hall
        a.hall("tatami", "shoji", "crimson", carpet="ar_rug_blue")
        a.put("castle_sword_rest", 32, 41.7, 1.8, pi).put("castle_scroll_stack", 24, 41.6, 1.6).put("castle_council_table", 40, 41.4, 1.5)
        for x in (19.4, 27.8, 36.2, 44.6):
            a.lamp("hoshi_andon", x, 41.2, 1.9, 1.1, None, 5., 4.5)

    @arena("M817", light=DUSK, sky="blood", shift=0)
    def _(a):                                                               # the Shadowlands
        a.land("ar_ash", rise=2.2, wave=.7).patches("ar_taint", 26).path("ar_blood", 30.4, 34.2)
        a.grove("dead", 15, (42, 54), s=(1.2, 2.0)).low("taint", 24).front("taint", 6, (.5, .8))
        for x, y, s in ((14, 45, 1.9), (30, 51, 2.4), (50, 46, 2.0)):
            a.put("scorp2_r_cool_rokugan_cliff_fold_buttress", x, y, s, a.rng.uniform(0, 6), -.8)
        a.put("shadowlands_oni_bones", 24.5, 39.6, 1.8, .4).put("shadowlands_broken_wall", 41, 41, 1.4, .1)
        for x in (20, 36.5):
            a.lamp("tortoise_cave_pool_lamp", x, 39.4, 1.3, 1.2, 0xff7ad0ff - (1 << 32), 5., 7.)

    @arena("M801", light=DUSK, sky="blood", shift=0)
    def _(a):                                                               # Shadowlands: the bone field
        a.land("ar_ash", rise=2.4, wave=.8).patches("ar_blood", 22).patches("ar_court", 12, (.4, 1.)).path("ar_ember", 30.8, 33.8)
        for cx, s in ((20, 1.), (43.5, 1.25)):                              # the ribs of something that was never small
            for i in range(7):
                x, h = cx - 6 * s + i * 2. * s, (2.2 + 2.2 * sin((i + 1) * pi / 8)) * s
                for side in (-1, 1):
                    pts = [(x + .25 * s * sin(k * .5), 45 + side * s * (.2 + 2.3 * sin(k * pi / 7)), a.h(x, 45) - .3 + h * k / 6) for k in range(7)]
                    for k in range(6):
                        w = .23 * s * (1 - k / 8)
                        (x0, y0, z0), (x1, y1, z1) = pts[k], pts[k + 1]
                        for u in range(6):
                            c0, s0, c1, s1 = cos(u * pi / 3) * w, sin(u * pi / 3) * w, cos((u + 1) * pi / 3) * w, sin((u + 1) * pi / 3) * w
                            a.g.quad([(x0 + c0, y0 + s0, z0), (x0 + c1, y0 + s1, z0), (x1 + c1, y1 + s1, z1), (x1 + c0, y1 + s0, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)], "ar_bone")
        a.put("hida_maw_skull", 31.4, 42.4, 1.9, pi, -.3).put("shadowlands_oni_bones", 24.6, 39.5, 1.7, .6).put("shadowlands_oni_bones", 40.6, 39.7, 1.9, 2.4).grove("dead", 9, (49, 56), s=(1.3, 2.)).low("taint", 16)
        for x in (28, 36.6):
            a.lamp("tortoise_cave_pool_lamp", x, 39.8, 1.3, 1.2, 0xffa040ff - (1 << 32), 5.4, 8.)

    @arena("M802", light=DUSK, sky="blood", shift=0)
    def _(a):                                                               # Shadowlands: the black river
        a.land("ar_ash", rise=.0, back=39.6).patches("ar_taint", 18, box=(8, 56, 20, 39.4)).path("ar_blood", 30.6, 34)
        for x in range(-14, 78, 6):                                         # tar, violet where the light catches it
            a.g.quad([(x, 39.6, F - .25), (x + 6, 39.6, F - .25), (x + 6, 59, F - .25), (x, 59, F - .25)], [(x / 9, 0), (x / 9 + .66, 0), (x / 9 + .66, 1), (x / 9, 1)], "ar_tar")
            a.g.quad([(x, 58.7, F - .3), (x + 6, 58.7, F - .3), (x + 6, 59, F + .2), (x, 59, F + .2)], [(x / 5, 0), (x / 5 + 1.2, 0), (x / 5 + 1.2, .2), (x / 5, .2)], "ar_taint")
        a.h = lambda x, y: F if y < 39.6 else F + .2 + max(0., y - 59) * .22
        B.ground(a.g, -14, 78, 59, 61, "ar_ash", F + .2, 5., 6.)
        xs = np.arange(-14, 79, 4.)
        for x0, x1 in zip(xs, xs[1:]):
            a.g.quad([(x0, 61, F + .2), (x1, 61, F + .2), (x1, 70, F + 2.4), (x0, 70, F + 2.4)], [(x0 / 5, 0), (x1 / 5, 0), (x1 / 5, 1.6), (x0 / 5, 1.6)], "ar_ash")
        a.grove("dead", 15, (59.6, 67), s=(1.5, 2.3)).low("taint", 22, (12, 52, 37, 39.2)).front("taint", 6, (.5, .8)).put("shadowlands_chasm_bridge", 32, 49, 1.9, pi / 2, .15)
        a.put("scorp2_m_shadowlands_tar_bridge_end", 32, 39.9, 1.5, 0).put("shadowlands_oni_bones", 42.4, 39.2, 1.6, .4)
        for x in (21, 28.6, 44):
            a.lamp("tortoise_cave_pool_lamp", x, 39.6, 1.3, 1.2, 0xc080ffff - (1 << 32), 5.4, 8.)

    @arena("M803", light=DUSK, sky="blood", shift=0)
    def _(a):                                                               # Shiro Hiruma: a court of the lost castle
        a.land("ar_flags", rise=.0, back=50, s=5.).patches("ar_moss", 18, (.5, 1.6)).patches("ar_ash", 12).wall(47, 4.6, cloth="cloth_crane")
        for x, w, h in ((21.5, 5., 3.4), (41, 3.6, 2.4)):                   # where the wall came down, piled at its foot
            for i in range(16):
                s = float(a.rng.uniform(.35, .95))
                bx, by, bz = x + a.rng.uniform(-w / 2, w / 2), 45.6 - a.rng.uniform(0, 2.4), F + a.rng.uniform(0, .5)
                B.box(a.g, bx, bx + s * 1.3, by, by + s, bz, bz + s * .8, "stone", s=3.)
        a.put("scorp2_b_crane_hiruto_courtyard_hall", 32, 45.4, 1.35, pi).low(["wind_grass", "smi_prop_bracken", "shadowlands_thorns"], 24, (12, 52, 39.6, 44)).front(["wind_grass"], 7)
        a.put("hoshi_arms_display", 25.4, 41.6, 1.3, pi)
        for x in (23, 37.4, 44):
            a.lamp("court_stone_lantern", x, 39.6, 1.3, 1.4, 0xa0c8ffff - (1 << 32), 5.4, 7.)

    @arena("M805", light=DUSK, sky="blood", shift=0)
    def _(a):                                                               # Shadowlands: the lava trees
        a.land("ar_basalt", rise=2.0, wave=.7).patches("ar_ember", 30, (.4, 1.5)).path("ar_ash", 30, 34.4)
        a.grove(["m450_shinomen_lava_trees_roots", "scorp2_m_shadowlands_dead_cedar"], 15, (41.6, 54), s=(1.3, 2.0)).low(["scorp2_v_autumn_crater_wreckage", "shadowlands_thorns"], 14)
        for x in (15, 24, 40, 49):
            a.put("volcano_cave_crusted_lava_bank", x, 39.4, 1.5, a.rng.uniform(-.4, .4))
            a.pools.append([x + .5, 1.5, 39.2, 6., 9., 0xff8a30ff - (1 << 32)])
        a.put("basalt_spires", 31, 47, 2.4, .5)

    @arena("M818")
    def _(a):                                                               # the road home
        road(a, "autumn", ["wind_grass", "smi_prop_bracken", "shadowlands_thorns"], "ar_storm", "ar_ash", gap=(28, 36))
        a.put("scorp2_m_hiruma_gate_ruin", 32, 43, 1.5, pi).put("phoenix_north_road_trail_stele", 24, 39.4, 1.2, pi).put("wall_watch_board", 40, 39.2, 1.4, pi)

    @arena("M825")
    def _(a):                                                               # the border meadow, two camps
        road(a, "green", "green", gap=(20, 44))
        for x in (17, 24, 40, 47):
            a.put("quarry_tent", x, 43.6, 1.6, pi)
        for x in (20.5, 27, 37, 43.5):
            B.banner(a.g, x, 40.6, a.h(x, 40.6) + 1.5, 2.8, "cloth_lion" if x < 32 else "cloth_dragon", 1.1)
        a.lamp("court_brazier", 32, 40, 1.4, 1.3)

    @arena("M851", light=DUSK)
    def _(a):                                                               # the Gusai ruins
        a.land("ar_moss", rise=1.4).patches("ar_meadow", 20).path("ar_flags", 29.8, 35)
        for i, x in enumerate(np.arange(8, 57, 4.1)):                       # broken courses of a palace wall
            if 6 <= i <= 7:
                continue
            hh = float(a.rng.uniform(1.6, 5.2))
            B.box(a.g, x, x + 4.15, 45, 46.6, F, F + 1.2 + hh * .6, "stone", s=5.)
            B.box(a.g, x + .3, x + 2.6, 45.2, 46.4, F + 1.2 + hh * .6, F + 1.2 + hh, "stone", s=5.)
        for x, hh in ((22, 4.2), (28.4, 2.4), (36.4, 5.), (43, 3.)):
            B.lathe(a.g, [(.55, 0), (.5, .3), (.42, .35), (.4, hh)], "crimson", 14, (x, 41.6, F + .1))
        a.low("camellia", 26).low("green", 26).grove("green", 9, (49, 57)).front("green", 9)

    @arena("M859", light=CAVE)
    def _(a):                                                               # the harbour tunnels
        mine(a, "ar_wet", "ar_cliff", "tortoise_prop_lantern", (21, 29, 37, 45))
        for x, n, s in ((17, "tortoise_prop_cargo", .8), (25, "smooth_coast_salt_crate", 1.8), (26.4, "cakon_staved_barrel", 1.5), (33, "historic_ship_chest", 1.5), (40, "tortoise_prop_net", 1.4), (41.8, "smooth_coast_salt_crate", 1.6)):
            a.put(n, x, 41, s, a.rng.uniform(-.4, .4))
        a.put("yasuki_cave_boat_landing", 48, 40.6, 1.3, pi)

    @arena("M861")
    def _(a):                                                               # the grove road by the River of Gold
        road(a, "autumn", ["wind_grass", "coast_flowers", "smi_prop_bracken"], "ar_autumn", "ar_leaves", n=17)
        a.grove("autumn", 12, (54, 59), s=(1.3, 1.8)).put("scorp2_m_kensu_field_jizo", 23.4, 39.2, 1.4, pi).put("court_stone_lantern", 40.6, 39.4, 1.3)

    @arena("M862", light=NIGHT, sky="stars", shift=0)
    def _(a):                                                               # the river at night
        a.land("ar_moss", rise=.0, back=41).patches("ar_meadow", 18, box=(8, 56, 20, 40)).path("ar_sand").sea(40.8, .3, 60.)
        a.h = lambda x, y: F if y < 41 else .25
        a.low("reed", 30, (10, 54, 39.4, 41.6), (1., 1.6)).front("reed", 7).put("tortoise_prop_sampan", 28, 44.6, 1.4, .2)
        a.h = lambda x, y: F + .4
        B.ground(a.g, -30, 94, 59, 76, "ar_moss", F + .4, 5., 8.)
        a.grove(["shutai_ward_willow"], 13, (60, 68), (-4, 68), (1.3, 1.9))
        a.h = lambda x, y: F
        for x in (20, 36, 45):
            a.lamp("court_stone_lantern", x, 39.2, 1.2, 1.4, None, 5.4, 7.)
        a.put("shutai_ward_willow", 15, 39.4, 1.4).put("shutai_ward_willow", 50, 39.4, 1.5, 2.)

    @arena("M863")
    def _(a):                                                               # the west marsh
        a.land("ar_moss", rise=1.1).patches("ar_storm", 18).patches("ar_sea", 16, (.8, 2.2), (8, 56, 36.8, 46), 6.).path("ar_wet", 30.4, 34.2)
        a.low("reed", 56, (10, 54, 36.8, 47), (1., 1.7)).front("reed", 9).grove(["shutai_ward_willow", "wls_prop_zelkova"], 11, (47, 57), s=(1.1, 1.6)).put("tortoise_prop_sampan", 40, 40.4, 1.2, .5)

    @arena("M864")
    def _(a):                                                               # the heart clearing
        a.land("ar_leaves", rise=1.8).patches("ar_autumn", 24).path("ar_meadow", 28.8, 35.8).grove(["traveler_diorama_maple", "iuchi_diorama_autumn_maple"], 17, (43, 57), gap=(28, 36), s=(1.2, 1.8))
        a.put("cloak_moss_root_stone", 32, 41.4, 2.4, pi).low(["coast_flowers", "wind_grass", "treaty_camellia_red"], 34).front("green", 9)
        for x in (26, 38):
            a.lamp("court_stone_lantern", x, 39.4, 1.2, 1.4)

    @arena("M865")
    def _(a):                                                               # the plains north of Shiro no Soshi
        a.land("ar_meadow", rise=.8, wave=.5).patches("ar_storm", 30).path("track", 29.4, 35.4).grove(["yr400_prop_pine", "wls_prop_zelkova"], 8, (46, 58), s=(1., 1.4))
        a.low("green", 64, (9, 55, 36.6, 50)).front("green", 14).put("phoenix_north_road_trail_stele", 24, 39, 1.3, pi).put("scorp2_r_warm_lion_west_road_rock_folds", 47, 49, 1.1, 1., -.6)

    @arena("M866")
    def _(a):                                                               # a street in the City of Masks
        a.land("ar_flags", rise=.0, back=50, s=5.)
        for x, n, s in ((12, "scorp2_b_phoenix_overland_merchant_porch_shop", 1.35), (21.4, "scorp2_mask_workshop", 1.3), (31.4, "scorp2_mask_teashop", 1.35), (41, "scorp2_b_phoenix_overland_paper_lantern_tea_house", 1.35), (51, "scorp2_mask_workshop", 1.3)):
            a.put(n, x, 44.6, s, pi)
        for x in (16.8, 26.4, 36.2, 46):
            B.banner(a.g, x, 41, F + 1.7, 2.8, "cloth_scorpion", 1.1)
            a.lamp("scorp2_m_kamen_temple_andon", x + 1.2, 40.4, 1.5, 1.2)
        a.put("scorp2_m_kamen_mask_display", 28.6, 40.6, 1.4, pi).put("scorp2_m_kamen_mask_display", 34.4, 40.6, 1.4, pi)

    @arena("M867")
    def _(a):                                                               # the temple paths
        a.land("ar_court", rise=.2).patches("ar_moss", 16).path("ar_flags", 29.6, 35).wall(49, cloth="cloth_scorpion").grove("autumn", 7, (44, 47), gap=(25, 39))
        a.put("scorp2_b_kamen_hiruto_courtyard_hall", 32, 45, 1.4, pi).put("scorp2_m_kamen_sun_statue", 24, 40.6, 1.6, pi).put("scorp2_m_kamen_sun_statue", 40, 40.6, 1.6, pi)
        for x in (20, 27.4, 36.6, 44):
            a.lamp("court_stone_lantern", x, 39.2, 1.2, 1.4)
        a.low("camellia", 16, (12, 52, 41, 43.5))

    @arena("M868", light=HALL)
    def _(a):                                                               # the Monastery of the Silent Self
        a.hall("ar_floor", "shoji", None, carpet="ar_rug_red", s=3.)
        for x in (23.6, 28, 36, 40.4):
            a.put("scorp2_m_kamen_mask_display", x, 41.7, 1.9, pi)
        a.put("scorp2_m_kamen_sun_statue", 32, 41.4, 1.7, pi)
        for x in (19.4, 27.8, 36.2, 44.6):
            a.lamp("scorp2_m_kamen_temple_andon", x, 41, 1.6, 1.2, None, 5., 5.)

    @arena("M869")
    def _(a):                                                               # the Ojatara valleys
        road(a, ["thunder_prop_juniper", "iuchi_diorama_autumn_maple", "yr400_prop_pine"], ["wind_grass", "coast_flowers", "smi_prop_bracken"], "ar_storm", "ar_autumn", "ar_clay", 14, rise=3.0, wave=.9)
        for x, y, s in ((15, 49, 1.7), (33, 55, 2.1), (49, 48, 1.6)):
            a.put("scorp2_r_warm_lion_west_road_rock_folds", x, y, s, a.rng.uniform(0, 6), -.8)
        a.put("scorp2_m_ojatara_grave_marker", 40, 39.2, 1.6, pi).put("snow_pass_way_shrine", 23.6, 39.6, 1.4, pi)

    @arena("M870", light=DUSK)
    def _(a):                                                               # the grave path
        a.land("ar_moss", rise=1.8).patches("ar_storm", 22).path("ar_court", 30, 34.6).grove("cedar", 14, (46, 57), s=(1.2, 1.7))
        for i in range(16):                                                 # rows of stones, some with a jizo
            x, y = 12 + (i % 8) * 5.4 + a.rng.uniform(-.6, .6), 39 + (i // 8) * 2.8 + a.rng.uniform(-.3, .3)
            a.put(["scorp2_m_toshi_kijo_gravestone", "wls_prop_grave", "scorp2_m_kensu_field_jizo", "scorp2_m_toshi_kijo_gravestone"][i % 4], x, y, 1.4, pi + a.rng.uniform(-.2, .2))
        for x in (22.4, 32.6, 42.8):
            a.lamp("court_stone_lantern", x, 38.8, 1.2, 1.4, None, 5., 7.)
        a.low(["wind_grass", "scorp2_m_tainted_poppy_clump", "treaty_camellia_white"], 26).front("green", 7)

    @arena("M871", light=DUSK)
    def _(a):                                                               # the mountain road at dusk
        road(a, "green", ["wind_grass", "smi_prop_bracken", "castle_tamori_stones"], "ar_storm", "ar_clay", "ar_clay", 13, rise=3.2, wave=1.)
        for x, y, s, n in ((14, 47, 1.6, "scorp2_r_warm_lion_west_road_rock_folds"), (31, 55, 2.0, "scorp2_r_cool_rokugan_cliff_fold_buttress"), (50, 46, 1.6, "scorp2_r_warm_lion_west_road_rock_folds")):
            a.put(n, x, y, s, a.rng.uniform(0, 6), -.8)
        a.lamp("court_stone_lantern", 40, 39, 1.3, 1.4)

    @arena("M872")
    def _(a):                                                               # the Dragon mountains
        road(a, ["traveler_diorama_pine", "yr400_prop_pine", "smi_prop_cedar"], ["wind_grass", "coast_flowers", "castle_tamori_stones"], "ar_meadow", "ar_rock", "ar_court", 14, rise=3.4, wave=1.1)
        for x, y, s in ((12, 47, 1.7), (24, 55, 2.0), (39, 56, 2.2), (52, 47, 1.7)):
            a.put("scorp2_r_cool_rokugan_cliff_fold_buttress", x, y, s, a.rng.uniform(0, 6), -1.)
        a.put("scorp2_m_dragon_togashi_stele", 41, 39, 1.7, pi).put("scorp2_m_togashi_garden_stone", 22.6, 39.6, 1.3)
        B.banner(a.g, 26, 40, a.h(26, 40) + 1.5, 2.8, "cloth_dragon", 1.1)

    @arena("M873", light=DUSK, sky="blood", shift=0)
    def _(a):                                                               # Tamori's Furnace
        lava(a)

    @arena("M874", light=DUSK, sky="blood", shift=0)
    def _(a):                                                               # the crater's mouth
        lava(a)

    @arena("M894", light=DUSK, sky="M871", shift=.13)
    def _(a):                                                               # the pilgrim road
        lava(a).put("scorp2_m_dragon_togashi_stele", 24, 38.4, 1.7, pi).put("court_stone_lantern", 33, 38.6, 1.3).put("court_stone_lantern", 43, 38.6, 1.3)

    @arena("M875")
    def _(a):                                                               # the valley road in autumn
        road(a, ["traveler_diorama_maple", "iuchi_diorama_autumn_maple", "iuchi_diorama_birch"], ["wind_grass", "smi_prop_bracken", "coast_flowers"], "ar_autumn", "ar_storm", "ar_clay", 17, rise=2.6, wave=.8)
        a.put("snow_pass_way_shrine", 41, 40, 1.4, pi)

    @arena("M876", light=CAVE)
    def _(a):                                                               # the pigeon cave
        mine(a, "ar_clay", "ar_claycliff", "hoshi_andon")
        for i, x in enumerate((17, 24, 25.6, 32, 40, 41.6, 48)):
            a.put("scorp2_m_autumn_yotomo_pigeon_house", x, 41 + (i % 2) * .4, 1.8, pi + a.rng.uniform(-.3, .3))
        a.put("cakon_staved_barrel", 29.6, 41, 1.4).put("scorp2_m_hoshi_rice_bale", 34.6, 41, 1.6).put("scorp2_m_hoshi_rice_bale", 35.8, 40.8, 1.5, .4)

    @arena("M877", light=CAVE)
    def _(a):                                                               # the vat chamber
        mine(a, "ar_clay", "ar_claycliff", "hoshi_andon")
        for i in range(9):
            a.put("scorp2_m_autumn_yotomo_storage_vat", 13.6 + i * 4.6, 41.2 + (i % 2) * .6, 2.3 if i % 2 else 1.8)
        a.put("oracle_rack_and_vat", 32, 40.8, 1.6, pi)

    @arena("M878", light=HALL)
    def _(a):                                                               # Shiro Iuchi's tower
        a.hall("ar_floor", "night", "cloth_unicorn", carpet="ar_rug_purple", s=3.)
        a.put("castle_scroll_stack", 24, 41.6, 1.7).put("castle_kitsuki_archive", 28.4, 41.6, 1.4, pi).put("castle_council_table", 36, 41.2, 1.5).put("castle_scroll_stack", 40, 41.6, 1.7, 1.)
        for x in (19.4, 32, 44.6):
            a.lamp("hoshi_andon", x, 41, 1.9, 1.1, None, 5.4, 6.)

    @arena("M879", light=CAVE)
    def _(a):                                                               # the jade mines
        mine(a, "ar_rock", "ar_jadecliff", colour=0x9affd0ff - (1 << 32))
        for x in (15, 24, 32.4, 40, 49):
            a.crystals(x, 41.6, s=1.1, glow=0x6affb0ff)
        a.put("scorp2_m_iuchi_mine_cart", 26.6, 39.8, 1.4, .5).put("scorp2_v_iuchi_jade_waymark", 37.6, 40.2, 1.4, pi).put("cakon_staved_barrel", 43, 40.4, 1.4)

    @arena("M880", light=CAVE)
    def _(a):                                                               # the deep gallery
        mine(a, "ar_rock", "ar_jadecliff", at=(18, 26, 38, 46), colour=0x9affd0ff - (1 << 32))
        for i, x in enumerate((13, 18, 23, 41, 46, 51)):
            a.crystals(x, 41.8 - (i % 2) * .9, s=1.7 if i % 2 else 1.2, n=9, glow=0x6affb0ff)
        a.put("cloak_moss_root_stone", 32, 41.4, 2.0, pi).put("scorp2_v_iuchi_jade_waymark", 28.4, 40.4, 1.6, pi).put("scorp2_v_iuchi_jade_waymark", 35.6, 40.4, 1.6, pi)

    @arena("M881", light=CAVE)
    def _(a):                                                               # the wind tunnel
        mine(a, "ar_court", "ar_rock", colour=0xbfe6ffff - (1 << 32))
        for x, s in ((16, 1.7), (25, 2.), (33, 1.6), (42, 2.1), (50, 1.7)):
            a.put("zumiki_ice_cave_crystal_curtain", x, 42, s, a.rng.uniform(-.5, .5))
        a.low(["castle_tamori_stones"], 14, (12, 52, 39, 41.6))

    @arena("M882", light=NIGHT)
    def _(a):                                                               # the storm room: every screen lit by lightning
        a.hall("ar_floor", "blue", "cloth_unicorn", carpet="ar_rug_blue", s=3.)
        a.put("castle_scroll_stack", 23.6, 41.6, 1.7).put("castle_scroll_stack", 40.4, 41.6, 1.7, 1.).put("castle_council_table", 32, 41.2, 1.6)
        for x in (19.4, 27.8, 36.2, 44.6):
            a.lamp("hoshi_andon", x, 41, 1.9, 1.1, None, 5.4, 7.)

    def street(a, houses, cloth, ground="ar_court", spots="track", back="green"):
        a.land(ground, rise=.4).patches(spots, 22).grove(back, 10, (52, 58))
        for i, x in enumerate((12, 22, 32, 42, 52)):
            a.put(houses[i % len(houses)], x, 45, 1.8 if "hut" in houses[i % len(houses)] else 1.3, 0 if "hut" in houses[i % len(houses)] else pi)
        for x in (17, 27, 37, 47):
            B.banner(a.g, x, 41.4, F + 1.6, 2.7, cloth, 1.1)
            a.lamp("court_stone_lantern", x + 1.4, 40, 1.2, 1.4)
        return a.low("green", 20, (10, 54, 40.6, 42.6))

    @arena("M883")
    def _(a):                                                               # Cakon
        street(a, ["cakon_hamlet_hut", "scorp2_b_unicorn_hiruto_courtyard_hall", "scorp2_b_ronin_overland_merchant_porch_shop"], "cloth_unicorn")
        a.put("cakon_wayside_jizo", 24.6, 39.6, 1.4, pi).put("cakon_staved_barrel", 35, 40.2, 1.4)

    @arena("M884")
    def _(a):                                                               # the canal log
        a.land("ar_storm", rise=.0, back=41).patches("ar_autumn", 24, box=(8, 56, 20, 40)).path("ar_deck", 29.8, 35, 4.).sea(40.6, .1, 56.)
        a.h = lambda x, y: F if y < 41 else 0.
        a.low("reed", 30, (10, 54, 39.4, 41.6), (1., 1.5)).front("green", 9).put("scorp2_m_kudo_cargo_boat", 27, 44, 1.5, .1).put("tortoise_prop_sampan", 41, 45.4, 1.3, -.2)
        a.h = lambda x, y: F + .4
        B.ground(a.g, -30, 94, 55, 76, "ar_autumn", F + .4, 5., 8.)
        a.grove("autumn", 15, (56, 66), (-2, 66), (1.2, 1.8))

    @arena("M885")
    def _(a):                                                               # the paddies
        a.land("ar_meadow", rise=.0, back=60).patches("ar_moss", 18)
        for r in range(3):                                                  # banked squares of water with rice in them
            for c in range(6):
                x, y = 5 + c * 9.2, 37.6 + r * 6.4
                B.box(a.g, x, x + 8.4, y, y + 5.4, F, F + .16, "ar_moss", s=4.)
                a.g.quad([(x + .4, y + .4, F + .18), (x + 8, y + .4, F + .18), (x + 8, y + 5, F + .18), (x + .4, y + 5, F + .18)], [(0, 0), (1.2, 0), (1.2, .8), (0, .8)], "ar_sea")
                for k in range(3):
                    a.put("cakon_rice_seedlings", x + 1.7 + k * 2.5, y + 1.7 + (k % 2) * 1.6, 1.1, 0, .12)
        a.grove("green", 11, (57, 60), s=(1.2, 1.7)).put("cakon_kakashi_indigo", 41, 40.4, 1.5, pi).put("cakon_kakashi_indigo", 21, 46.6, 1.5, pi).path("track", 29.8, 34.8).front("green", 10)

    @arena("M886", light=NIGHT, sky="stars", shift=0)
    def _(a):                                                               # Tomie Cho's hut
        a.land("ar_moss", rise=1.6).patches("ar_meadow", 18).path("ar_clay", 30, 34.4).grove("cedar", 15, (46, 57), gap=(27, 37), s=(1.2, 1.7))
        a.put("cakon_riverside_hut", 32, 42.4, 2.2, 0).put("cakon_staved_barrel", 28, 40.4, 1.4).put("floating_flowers_fish_stall", 38.6, 41.6, 1.3, pi)
        for x in (26, 35.6, 44):
            a.lamp("court_stone_lantern" if x != 35.6 else "court_brazier", x, 39.6, 1.3, 1.3, None, 5.6, 8.)
        a.low(["smi_prop_bracken", "coast_flowers", "wind_grass"], 34).front("green", 8)

    @arena("M888")
    def _(a):                                                               # the river road in winter
        a.land("snow", rise=.0, back=41).path("ar_court", 29.8, 35).patches("ring_air", 10, box=(8, 56, 36, 40)).sea(40.8, .2, 58.)
        a.h = lambda x, y: F if y < 41 else .1
        a.low(["winter_river_frost_reed"], 30, (10, 54, 38.6, 41), (1., 1.5)).front(["winter_river_frost_reed"], 7).put("akodo_winter_pass_pine", 14, 39, 1.4).put("akodo_winter_pass_pine", 50, 39, 1.5, 2.)
        for x in (24, 40):
            a.lamp("treaty_snow_lantern", x, 38.8, 1.4, 1.4, None, 5., 6.)
        a.h = lambda x, y: F + .5
        B.ground(a.g, -30, 94, 57, 78, "snow", F + .5, 5., 8.)
        a.grove("snow", 16, (58, 68), (-2, 66), (1.3, 1.9))

    @arena("M889", light=NIGHT, sky="storm", shift=0)
    def _(a):                                                               # the jetties in the storm
        B.ground(a.g, -14, 78, 8, 40, "ar_deck", F, 4., 8.)
        B.box(a.g, -14, 78, 40, 40.4, -1.6, F + .12, "dark")
        for x in np.arange(8, 58, 5.):                                      # mooring posts with a turn of rope
            B.lathe(a.g, [(.24, -2), (.24, 1.3), (.3, 1.32), (.3, 1.5), (.02, 1.55)], "dark", 10, (x, 40.2, F))
            B.lathe(a.g, [(.29, .75), (.29, 1.0)], "straw", 10, (x, 40.2, F))
        a.sea(40.4, -.5)
        a.put("m630_harbor_market_house", 17, 44, .9, pi, -.2).put("scorp2_m_kudo_cargo_boat", 32, 43.4, 1.7, .1, -1.).put("tortoise_prop_sampan", 44, 43, 1.5, -.3, -1.)
        a.put("tortoise_prop_net", 38.4, 38.8, 1.4).put("smooth_coast_salt_crate", 27, 38.8, 1.7).put("cakon_staved_barrel", 28.4, 38.8, 1.5)
        for x in (22, 35, 46):
            a.lamp("tortoise_prop_lantern", x, 38.8, 1.4, 1.5, None, 5.6, 8.)
    return A


# --------------------------------------------------------------------------------------------------- writing
def lights():
    p = PROJECT / "resource/renderset.json"
    raw = p.read_text(encoding="utf8")
    d = json.loads(raw)
    base = next(r for r in d["rendersets"] if r["id"] == "rt_mini_bright")
    rgba = lambda v: v - (1 << 32) if v >= 1 << 31 else v
    for key, (sun, power, head, pitch, sky, diff, haze) in LIGHTS.items():
        s = copy.deepcopy(base)
        s.update(id=key, name={"en": "Arena: " + key[9:], "ja": "Arena: " + key[9:]})
        s["envlights"][0].update(color=rgba(sun), scolor=rgba(sun), power=power, head=head, pitch=pitch)
        s["ibl"].update(iblcolor=rgba(sky), ibldiff=diff)
        s["fog"]["density"] = haze
        d["rendersets"] = [r for r in d["rendersets"] if r["id"] != key] + [s]
    p.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf8", newline="")


def painted(kind):
    """a night full of stars, or a storm front: the wide picture behind an arena"""
    rng, yy = np.random.default_rng(77 if kind == "stars" else 78), np.linspace(0, 1, 640)[:, None, None]
    c = lambda s, n: np.asarray(Image.fromarray((B.cloud(s, 1024, n) * 255).astype("uint8")).resize((1536, 640), Image.BICUBIC), float)[..., None] / 255
    if kind == "stars":
        im = np.array((34, 40, 120)) * (1 - yy) + np.array((92, 116, 210)) * yy + c(80, 4) ** 2 * np.array((190, 90, 200)) + c(81, 6) ** 3 * np.array((60, 170, 220))
        s = Image.fromarray(np.clip(im, 0, 255).astype("uint8"))
        d = ImageDraw.Draw(s)
        for _ in range(900):
            x, y, r = rng.uniform(0, 1536), rng.uniform(0, 640), rng.choice([.6, .9, 1.4, 2.3], p=[.5, .3, .15, .05])
            d.ellipse((x - r, y - r, x + r, y + r), fill=[(255, 255, 255), (255, 236, 190), (190, 220, 255)][int(rng.integers(3))])
        return s
    n = c(82, 5) * .6 + c(83, 12) * .4
    if kind == "blood":                                                     # the Shadowlands' burning evening
        im = np.array((96, 30, 90)) * (1 - yy) + np.array((255, 142, 74)) * yy + (n - .45) * np.array((190, 96, 110))
        return Image.fromarray(np.clip(im, 0, 255).astype("uint8"))
    im = np.array((70, 92, 160)) * (1 - yy) + np.array((206, 176, 214)) * yy + (n - .4) * np.array((150, 150, 170))
    s = Image.fromarray(np.clip(im, 0, 255).astype("uint8"))
    d = ImageDraw.Draw(s)
    for x in (180, 520, 930, 1300):                                         # lightning down to the horizon
        p, y = [(x, 0)], 0
        while y < 330:
            y += int(rng.integers(18, 44))
            p.append((p[-1][0] + int(rng.integers(-26, 27)), y))
        d.line(p, fill=(214, 206, 255), width=7)
        d.line(p, fill=(255, 255, 255), width=3)
        d.line([p[4], (p[4][0] + 34, p[4][1] + 40), (p[4][0] + 30, p[4][1] + 84)], fill=(240, 236, 255), width=2)
    return s


def sky_name(sky, shift):
    return "arena_%s_%d.webp" % (sky.lower(), round(shift * 100))


def backdrop(sky, shift):
    """the panorama, moved up so its far hills show above the arena's edge (the low camera's horizon is near the top)"""
    im = painted(sky) if sky in ("stars", "storm", "blood") else Image.open(PROJECT / ("resource/mapbg/%s.webp" % sky)).convert("RGB")
    im = im.crop((0, int(im.height * shift), im.width, im.height)).resize((1536, 640), Image.LANCZOS)
    im.save(PROJECT / "resource/mapbg" / sky_name(sky, shift), quality=88)


def apply_maps(m):
    """camera, light and sky of the arenas in map.json (also called by gen_maps.py)"""
    arenas()
    for mid, (light, sky, shift) in PLAN.items():
        m[mid]["rsetid"] = light
        if mid in SHADOWS:
            m[mid]["weather"] = copy.deepcopy(m["M817"]["weather"])         # (falling ash)
        if light not in (HALL, CAVE):
            m[mid]["bg"] = {"tex": "/resource/mapbg/" + sky_name(sky, shift), "type": "tex"}
    for mid, arena in PLACE.items():
        for g in m[mid]["encount"]:
            if g.get("mapid") in SHADOWS + ["M808", "M847"]:
                g["mapid"] = arena
    for mid in list(PLAN) + LOWER:
        for k in m[mid]["marker"].values():
            if k.get("name") == "*maincam":
                k.update(copy.deepcopy(CAMERA))


def main():
    mp = PROJECT / "data/map.json"
    if "--maps" in sys.argv or "--check" in sys.argv:                       # only the camera, light and sky rows of map.json
        m = json.loads(mp.read_text(encoding="utf8"))
        was = json.dumps(m)
        apply_maps(m)
        same = json.dumps(m) == was
        print("arena rows are up to date" if same else "arena rows of map.json differ")
        if "--maps" in sys.argv:
            mp.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf8", newline="")
        return sys.exit(0 if same or "--maps" in sys.argv else 1)
    A = arenas()
    ids = [a for a in sys.argv[1:] if a in A] or list(A)
    pictures()
    lights()
    ip = ENV / "index.json"
    raw = ip.read_text(encoding="utf8")
    ix = json.loads(raw)
    indent = 2 if raw.startswith("{\n") else None
    for mid in ids:
        a = A[mid]()
        B.put("arena_" + mid, a.g)
        row = {"terrain": "mini_arena_" + mid, "hideStockScenery": True, "renderPreset": a.light, "placements": a.props, "poolLights": a.pools}
        if a.water is not None:
            B.put("arena_%s_sea" % mid, a.water)
            row["water"] = "mini_arena_%s_sea" % mid
            if a.sea_mode == "lava":
                row["waterMode"] = "lava"
            else:
                row["waterSequence"] = {"prefix": "early_crane_rolling_", "frames": 36, "seconds": 23.6}
        ix[mid] = row
        if a.light not in (HALL, CAVE):
            backdrop(*PLAN[mid][1:])
    ip.write_text(json.dumps(ix, ensure_ascii=False, indent=indent, separators=None if indent else (",", ":")), encoding="utf8", newline="")
    m = json.loads(mp.read_text(encoding="utf8"))
    apply_maps(m)
    mp.write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf8", newline="")
    total = 0
    for n in B.MADE:
        for ext in (".pm", ".mdl"):
            shutil.copyfile(B.WORK / ("mini_%s%s" % (n, ext)), ENV / ("mini_%s%s" % (n, ext)))
            total += (ENV / ("mini_%s%s" % (n, ext))).stat().st_size
    for p in sorted((B.WORK / "tex").glob("mini_*.png")):
        if p.name.startswith(("mini_ar_", "mini_cloth_")) or not (ENV / "tex" / p.name).exists():
            shutil.copyfile(p, ENV / "tex" / p.name)
            total += p.stat().st_size
    print("%d arenas, %d models, %.1f MB" % (len(ids), len(B.MADE), total / 1e6))


if __name__ == "__main__":
    sys.path.insert(0, str(R / "tools"))
    import build_mini3d as B
    main()
