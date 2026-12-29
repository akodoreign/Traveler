"""Make a hand-scuffed field boundary. The terrain itself remains the wrestling surface."""
from math import cos, pi, sin
from pathlib import Path
from random import Random

from borders.mesh import Mesh, pm, smdl

ENV = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/resource/native_environment"
NAME = "hiruma_field_marks"
RADIUS = 2.3


def marks():
    g = Mesh()
    rng = Random(244)
    rand = rng.uniform
    # The busiest paving in these outdoor sets peaks 0.019 above the terrain.
    # Heights are snapped to 1/128 by smdl. Keep the broad scrape under the chalk.
    def arc(a, r, h):
        return r * cos(a), h / 128, r * sin(a)

    def ribbon(a, b, r, s, w, v, h, material, tint):
        points = [arc(a, r-w, h), arc(b, s-v, h), arc(b, s+v, h), arc(a, r+w, h)]
        g.quad(material, points, [(x, z) for x, _, z in points], tint)

    # A heel dragging a furrow, followed by handfuls of pale powdered stone.
    def radius(a):
        return RADIUS + .024*sin(5*a) + .016*sin(11*a) - .012*cos(3*a)

    for i in range(192):
        a, b = pi*i/96, pi*(i+1)/96
        r, s = radius(a), radius(b)
        ribbon(a, b, r, s, rand(.06, .106), rand(.063, .095), 3, "rs1_detail_earth", (171, 146, 121))
        if i not in (7, 43, 44, 82, 115, 136, 158, 160, 179):
            v = rng.randint(208, 255)
            ribbon(a, b, r, s, rand(.021, .050), rand(.022, .048), 4, "mini_white", (v, v, v-14))
        if rng.random() < .68:
            d = rng.choice([-1, 1])*rand(.065, .15)
            ribbon(a, a+rand(.007, .028), r+d, s+d, .013, .006, 4, "mini_white", (226, 218, 189))

    # Loose dirt kicked out by heels and a short broken toe mark on each side.
    for side in (-1, 1):
        for j in range(24):
            x, z = side*rand(.34, 1.64), rand(-.6, .55)
            d = rand(.08, .38)
            g.quad("rs1_detail_earth", [(x-d, 3/128, z), (x-.04, 3/128, z+.042),
                                       (x+.045, 3/128, z+.031), (x+.08, 3/128, z)],
                   col=(198, 177, 148))
        for j in range(13):
            if j == 9:
                continue
            x, z = side*rand(.46, .49), -.39 + j*.06
            g.box("mini_white", x-.028, x+rand(.01, .039), 0, 4/128, z, z+.062, faces="t")
    return g


def sawdust():
    """A raked patch of sawdust over the flagstones outside the Wall barracks."""
    g = Mesh()
    rng = Random(535)
    def vertex(a, radius):
        return radius*cos(a), .015625, radius*sin(a)
    outer = [vertex(i*pi/72, 2.58 + .082*sin(i*.46) + rng.uniform(-.074, .074)) for i in range(144)]
    for i, point in enumerate(outer):
        tri = [(0, .015625, 0), point, outer[i-1]]
        g.tris("sumai_clay", tri, [(0, 1, 2)], [(x*.78, z*.78) for x, _, z in tri],
               [(229, 203, 163), (190, 159, 123), (190, 159, 123)])
    for _ in range(265):
        a, d = rng.uniform(0, 2*pi), rng.uniform(2.4, 2.9)
        x, _, z = vertex(a, d)
        g.box("sumai_straw", x, x+rng.uniform(.02, .08), 0., 3/128, z, z+.028, faces="t")
    return g


def assets():
    files = {}
    for name, mesh in ((NAME, marks()), ("hiruma_sawdust", sawdust())):
        data, lo, hi = smdl(mesh, list(mesh.parts))
        mats = [(tex, .99, tex + ".png") for tex in mesh.parts]
        files[name + ".mdl"] = data
        files[name + ".pm"] = pm(name, lo, hi, mats).encode()
    return files


if __name__ == "__main__":
    for name, data in assets().items():
        (ENV / name).write_bytes(data)
