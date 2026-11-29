"""Collision and receiving points for the reviewed Gusai ruins."""

import numpy as np

LANES = {
    "M310": (
        ((29, 22), (40, 22), (50, 19), (56, 18), (65, 21), (75, 23), (84, 24), (92, 21), (101, 20), (131, 20)),
        ((84, 24), (80, 29)),
    ),
    "M311": (
        ((28, 22), (42, 22), (48, 22), (55, 22), (66, 24), (101, 24)),
        ((54, 22), (59, 25), (60, 26)),
        ((60, 22), (66, 19), (72, 16), (77, 14), (82, 13)),
        ((96, 24), (96, 27)),
    ),
    "M312": (((29, 19), (43, 19), (50, 18), (57, 17), (64, 15)), ((57, 17), (56, 22))),
}
LANDINGS = {
    "M309": ([124, 4, 19, 1], [146, 4, 24, 1]),
    "M310": ([103, 3, 20, 1], [126, 3, 20, 1]),
}


def fit_gusai(world, events, gm):
    z, x = np.indices(world.blk.shape, dtype=float)
    if world.mid == "M309":
        ridge = 137.9 + 3.9 * np.cos(z * .137) + 1.15 * np.sin(z * .265)
        rock = (x >= ridge) & (np.abs(z - 24.23) >= 4.45)
        world.blk[rock] = gm.STONE
        world.hgt[rock] = 16
        world.walls.extend((int(a), int(b)) for b, a in np.argwhere(rock))
    else:
        clear = np.zeros_like(world.blk, dtype=bool)
        for path in LANES[world.mid]:
            for (ax, az), (bx, bz) in zip(path, path[1:]):
                dx, dz = bx - ax, bz - az
                t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
                width = 2.75 if world.mid == "M310" and 55 <= ax <= 75 else 2.25
                clear |= (x - ax - t * dx) ** 2 + (z - az - t * dz) ** 2 <= width ** 2
        world.blk[clear & (world.blk == gm.STONE)] = gm.STONEW
        world.hgt[clear] = 2
        world.hgt[world.blk == gm.STONE] = 16
        world.walls = [(a, b) for a, b in world.walls if not clear[b, a]]
        world.objs = [o for o in world.objs if o["t"] != "fb" or o["fbtype"] != 20]
    if world.mid in LANDINGS:
        before, after = LANDINGS[world.mid]
        if events.ev["#2#"]["pos"] != before:
            raise ValueError(f"{world.mid} receiving point changed")
        events.ev["#2#"]["pos"] = after[:]
