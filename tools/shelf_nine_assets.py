"""The uncatalogued shelf in the Doji stacks. Dimensions are in metres."""
from pathlib import Path
import random

from borders.mesh import Mesh
from port_cargo_assets import box
from river_charge_assets import art


def build(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    g = Mesh()
    # Indigo lacquer, exposed wooden edges and tarnished corner hardware.
    dark, rim = (32, 43, 57), (101, 70, 49)
    gold, light = (168, 117, 55), (217, 180, 104)
    box(g, 0, .045, .154, 1.46, 1.935, .042, (50, 36, 33))
    for side in (-1, 1):
        x = side * .712
        box(g, x, 0., 0., .075, 2., .39, dark)
        box(g, x, .075, -.196, .037, 1.87, .011, rim)
        for y in (.048, 1.834):
            box(g, x, y, -.207, .081, .121, .014, gold)
            for dy in (.024, .097):
                g.tube("ink", (x,y+dy,-.215), (x,y+dy,-.223), .009, 8, col=light)
    for y in (.015, 1.925):
        box(g, 0., y, 0., 1.53, .068, .42, dark)
        box(g, 0., y+.026, -.211, 1.54, .012, .01, gold)
    rng = random.Random(508)
    colours = [(65,90,112), (125,55,45), (67,97,85), (161,122,62),
               (81,68,91), (45,61,80), (117,79,52)]
    paper = [(205,178,132), (233,216,176), (188,154,109)]
    for j in range(5):
        y = .092 + .367*j
        box(g, 0., y, -.012, 1.354, .033, .381, rim)
        box(g, 0., y+.003, -.205, 1.358, .022, .01, dark)
        for i in range(4):
            x = (i-1.5)*.333
            base = y+.033
            if (2*j+i)%5 == 1:
                # Rolled documents with paper cores and bindings.
                for n in range(3):
                    for a in range(3-n):
                        u, v = x+.091*(a-1+.5*n), base+.045+n*.079
                        g.tube("ink", (u,v,-.153), (u,v,.125), .045, 12, col=rng.choice(colours))
                        for r,z,c in ((.038,-.158,paper[n]), (.012,-.162,dark)):
                            g.tube("ink", (u,v,z), (u,v,z+.006), r, 12, col=c)
            else:
                # Stack bound folios flat. Stagger the spines and title slips.
                for k in range(rng.randint(3,6)):
                    c, h = rng.choice(colours), rng.uniform(.031,.047)
                    u, v = x+rng.uniform(-.012,.012), -.144+rng.uniform(-.041,.02)
                    w = rng.uniform(.252,.303)
                    box(g, u, base, v+.13, w, h, .26, c)
                    box(g, u, base+.005, v, w-.017, h-.01, .005, rng.choice(paper))
                    box(g, u+.046, base, v-.004, .031, h, .008, c)
                    base += h
    # A small brass nine in tally strokes on a black plaque.
    box(g, 0., 1.839, -.225, .245, .16, .025, dark)
    for n in range(9):
        x = .021*(n-4)+.009*(n//3-1)
        box(g, x, 1.889, -.243, .009, .061, .011, light)
    art(folder, "shelf_nine", g)


if __name__ == "__main__":
    import sys
    build(Path(sys.argv[1]) / "resource/native_environment")
