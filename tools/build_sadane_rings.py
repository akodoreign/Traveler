"""Build the four open Sadane rings with textures from the encounter maps."""
from math import cos, pi, sin
from pathlib import Path

from borders.mesh import Mesh, pm, smdl

OUT = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/resource/native_environment"
FLOORS = {"market": "scorp2_cave_paving", "garden": "rs1_detail_earth",
          "gate": "rs1_detail_paving", "keep": "castle_rs1_scorpion_floor"}


def ring(g):
    def point(a, r):
        return (r * .645 * cos(a), .024, r * .645 * sin(a))

    for i in range(160):
        a, b = pi * i / 80, pi * (i + 1) / 80
        for r, w in [(4.78, .075), (4.57, .032)]:
            if i % 20 in (0, 19):
                continue
            g.quad("mini_white", [point(a, r), point(b, r), point(b, r+w), point(a, r+w)])
        if i % 20 == 0:
            g.quad("mini_white", [point(a, 4.40), point(a+.032, 4.70), point(a, 5), point(a-.032, 4.70)])


def hedge(g, x, z, w, d, h):
    # A pale clipped edge above darker leaves, with a low stone kerb.
    g.box("castle_rs1_scorpion_stone", x, x+w, -.04, .24, z, z+d, 1.8)
    g.box("rs1_hedge_boxwood", x+.035, x+w-.035, .22, h-.1, z+.035, z+d-.035, 1.35, (199, 216, 192))
    g.box("rs1_hedge_boxwood", x+.10, x+w-.10, h-.11, h, z+.10, z+d-.10, 1.35)


def build(kind):
    g = Mesh()
    g.box(FLOORS[kind], -22, 22, -.2, 0, -7, 26, 3.6, col=(174, 163, 152) if kind in ("gate", "garden") else (245, 245, 245), faces="t")
    ring(g)
    if kind == "market":
        g.box("scorp2_cave_rock", -21, 21, -.1, 12, 10, 12, 3.7)
    elif kind == "garden":
        for side in (-1, 1):
            x = -11 if side < 0 else 1.55
            hedge(g, x, 5.55, 9.45, 1.45, 2.02)
            hedge(g, -7 if side < 0 else 5.6, -3.5, 1.4, 9.1, 1.64)
            hedge(g, -2.95 if side < 0 else 1.55, 7, 1.4, 3.2, 2.02)
        hedge(g, -12, 11, 24, 2, 2.65)
    elif kind == "gate":
        for x in (-18, 3.8):
            g.box("castle_rs1_scorpion_plaster", x, x+14.2, 0, 3.1, 8.1, 9, 2)
            g.box("castle_rs1_scorpion_stone", x, x+14.2, 0, .65, 8, 8.15)
            g.box("castle_rs1_scorpion_wood", x, x+14.2, 3.06, 3.34, 7.8, 9)
    else:
        for i in range(-4, 4):
            x = 3.0 * i
            g.box("mini_screen_scorpion", x, x+3, .03, 4.45, 6.3, 6.5, 3)
            g.box("castle_rs1_scorpion_wood", x-.1, x+.1, 0, 5, 6, 6.33)
        for y in (.18, 3.72):
            g.box("castle_rs1_scorpion_wood", -16, 16, y, y+.16, 5.98, 6.2)
    name = "mini_sadane_" + kind
    data, lo, hi = smdl(g, list(g.parts))
    (OUT / (name + ".mdl")).write_bytes(data)
    mats = [(tex, .94, tex + ".png") for tex in g.parts]
    (OUT / (name + ".pm")).write_text(pm(name, lo, hi, mats), newline="\n")


if __name__ == "__main__":
    for setting in FLOORS:
        build(setting)
