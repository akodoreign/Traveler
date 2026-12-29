"""Validate the native maze models against the game's half-metre collision grids."""
import re
import sys
from pathlib import Path

import numpy as np
from borders import world
import human_fit as hf
from terrain_sample import heights

MAZES = [f"M{i}" for i in [*range(171,178),458,459,460,*range(465,470)]]


def test_maze_terrain(folder=None):
    count = 0
    for mid in MAZES:
        b = world.blocks(mid)
        terrain = world.INDEX[mid]["terrain"]
        text = world.text(terrain)
        file = re.search(r'modeldata = "([^"]+)"', text)[1]
        mesh = hf.Mesh((folder/file).read_bytes() if folder else hf.read(world.KIT+file))
        assert np.isfinite(mesh.points).all(), mid
        assert len(mesh.faces) == len(re.findall(r'texture0 = "', text)), mid
        slot = next(i for i,n in enumerate(re.findall(r'texture0 = "([^"]+)"',text)) if "waste_taint" in n)
        assert all(0 <= f.min() and f.max() < len(mesh.points) for f in mesh.faces), mid
        assert len(mesh.faces[slot]) > 10000, (mid,"old wall geometry is still present")
        top = heights(mesh, range(len(mesh.faces)), b["W"], b["D"])
        assert np.isfinite(top).all(), (mid,"holes",np.argwhere(~np.isfinite(top))[:5])
        delta = top - .5 * b["top"]
        # Non-walkable fittings such as the chasm bridge rails can be above
        # the floor. Sample the rock layer independently from those fixtures.
        cliff = heights(mesh,[slot],b["W"],b["D"])
        walk = b["reach"]
        off = walk & np.isfinite(cliff) & (abs(cliff - .5*b["top"]) > .075)
        assert not off.any(), (mid,"shifted cliff",np.argwhere(off)[:5])
        assert not (walk & (delta < -.075)).any(), (mid,"lost floor")
        count += walk.sum()
        print(mid, int(walk.sum()), "walkable centres,", len(mesh.faces[slot]), "cliff faces")
    print(len(MAZES),"maps,",count,"walkable centres")


if __name__=="__main__":
    test_maze_terrain(Path(sys.argv[1]) if len(sys.argv)>1 else None)
