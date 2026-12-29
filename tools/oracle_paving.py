"""Restore the paving at the Oracle's shrine without touching the doors or roofs."""
from argparse import ArgumentParser
from borders.world import KIT, PRJ, read
from coast_road import Surface, rebuild

SOURCE = "m438_oracle_shrine_exterior"
DEST = "m438_oracle_paving.mdl"
ORIGINAL = "0d43f83db0dcc07df6f545223b12546bd229dea68dad45889201d0de34143e39"
ROAD, SCARLET = 7, 8
HEIGHT = 2.0185546875


# The surface had separate, unmatched strips running along the avenue and
# under the stoops. Follow the half-metre block grid. Leave the six inset
# house foundations and all levels below the street untouched.
PAVING = Surface("m438", ORIGINAL, 168, 62, 10, HEIGHT, SCARLET, ROAD,
                 ((30, 40, 27, 33), (60, 74, 27, 35), (80, 92, 27, 34),
                  (102, 109, 28, 33), (118, 130, 27, 34), (132, 140, 28, 34)), 10)


def repair(data):
    return rebuild(PAVING, data, tiered=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    pm = PRJ / KIT / (SOURCE + ".pm")
    dest = PRJ / KIT / DEST
    changed = repair(read(KIT + SOURCE + ".mdl"))
    desc = pm.read_bytes().replace((SOURCE + ".mdl").encode(), DEST.encode())
    assert desc.count(DEST.encode()) == 1
    if args.apply:
        dest.write_bytes(changed)
        pm.write_bytes(desc)
    assert pm.read_bytes() == desc and dest.read_bytes() == changed
