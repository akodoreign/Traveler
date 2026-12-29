"""Fractured slate for the Egg Cave ceiling and the side passage."""
from math import cos, sin, tau
from random import Random

import numpy as np

from quarry_clues import Shape


def triangle(mesh, centre, a, b, c, colour):
    """Flat faces along bedding planes, with a sharp break between facets."""
    n = np.cross(b-a, c-a)
    if np.dot(n, a-centre) < 0:
        b, c, n = c, b, -n
    n /= np.linalg.norm(n)
    base = len(mesh.xyz)
    for p in (a, b, c):
        mesh.vert(p, n, colour)
    mesh.faces.extend((base, base+1, base+2))


def slab(mesh, seed, centre, extent, yaw, tone, tilt=0):
    # All randomness belongs to the mesh, never the quest's random stream.
    rng = Random(seed)
    count = rng.randint(5, 8)
    centre = np.array(centre)
    stone = np.array([.29, .424, .537]) * tone
    profile = []
    for i in range(count):
        angle = tau * (i + rng.uniform(-.18, .18)) / count
        r = rng.uniform(.76, 1.24)
        profile.append((r*cos(angle), r*sin(angle)))

    def vertex(x, y, z):
        x *= extent[0]
        z *= extent[2]
        y = y * extent[1] + z * tilt
        return centre + np.array([x*cos(yaw)-z*sin(yaw), y, z*cos(yaw)+x*sin(yaw)])

    ledge = rng.uniform(-.25, .25)
    # The recessed, dark fault and exposed lip follow the same irregular
    # footprint as the underside. The cap has a separate shear angle.
    rings = []
    for height, scale, jitter in ((-1, .74, .24), (-.47, .98, .15),
                                  (ledge, 1., .08), (ledge+.06, .91, .06),
                                  (ledge+.12, .995, .05), (.91, .79, .24)):
        row = []
        for x, z in profile:
            b = scale + rng.uniform(-jitter, jitter)
            y = height + rng.uniform(-jitter,jitter)
            row.append(vertex(x*b + height*.17, y, z*b - height*.14))
        rings.append(row)

    for i in range(count):
        j = (i+1) % count
        for k, brightness in enumerate((.74, .86, .54, 1.22, 1.)):
            a, b = rings[k], rings[k+1]
            hue = stone * brightness * rng.uniform(.81, 1.09)
            triangle(mesh, centre, a[i], a[j], b[i], hue)
            triangle(mesh, centre, b[i], a[j], b[j], hue * rng.uniform(.9, 1.12))
        for row, height, light in ((rings[0], -1.03, .73), (rings[-1], 1.06, 1.1)):
            triangle(mesh, centre, row[i], row[j], vertex(.12*height, height, 0),
                     stone * light * rng.uniform(.94, 1.08))


def write_stone(root):
    for i, (name, dims, tone) in enumerate((("shale", (.43,.23,.32), 1.02),
                                           ("flake", (.48,.12,.27), 1.13),
                                           ("slab", (.49,.27,.36), .9),
                                           ("shard", (.38,.16,.21), .98))):
        rock = Shape()
        slab(rock, 77+i, (0.,.09,0.), dims, 0, tone)
        rock.save(root, "ryozo_"+name)

    cleft = Shape()
    # The dark inset extends behind the uneven overhang. Keep a clear
    # gap for Ryozo's shoulders between the large, undercut jambs.
    throat = np.array([[-.11,-.04,-1.12], [-.15,.48,-.96], [-.14,.97,-.67],
                       [-.1,1.18,.31], [-.13,.95,.88], [-.14,.32,1.04], [-.1,-.05,1.14]])
    for a, b in zip(throat, np.roll(throat,1,axis=0)):
        triangle(cleft, np.array([-.82,.48,0.]), a, b, np.array([-.19,.54,.02]),
                 np.array([.014,.024,.03]))
    for i, (pos, ext, yaw, light, slope) in enumerate((
        ((-.11,.25,-1.21), (.56,.61,.53),  .19,.75, -.17),
        ((-.12,.76,-1.05), (.58,.38,.54), -.26,.92, .21),
        ((-.22,.86, 1.03), (.61,.36,.54),  .27,.82, -.06),
        ((-.07,.36, 1.18), (.54,.55,.52), -.41,.83, -.33),
        ((-.18,1.25,-.57), (.58,.32,.94),  .12,.94, .22),
        ((-.13,1.25, .40), (.61,.31,.88), -.17,1.02,-.17),
        ((-.16,1.47, .02), (.45,.24,.79), -.11,.78, .19),
        (( .39,.16, 1.23), (.43,.28,.48), -.17,.87, -.32),
        (( .31,.38,-1.28), (.46,.33,.41), -.57,.95, -.12),
        (( .71,.09,-1.11), (.32,.14,.51),  .34,1.02,-.12),
    )):
        slab(cleft, 910+i, pos, ext, yaw, light, slope)
    rng = Random(381)
    for j in range(16):
        r = rng.uniform(.058, .188)
        pos = (rng.uniform(.42,1.18), .036, (-1)**j * rng.uniform(.73,1.74))
        slab(cleft, 733+j, pos, (r,r*.58,r*.78), j*1.36, rng.uniform(.72,1.18))
    cleft.save(root, "ryozo_cleft")
