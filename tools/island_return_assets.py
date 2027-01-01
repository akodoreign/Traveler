"""The same indigo cloth under eleven finds and through both pairs of hands."""
from math import pi, sin
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from human_fit import table
from kitsuki_hands import X, Y, Z, FINGERS, orientation
from river_charge_assets import art

BANK = "native_environment/island_return"
ROLES = ("trav_natsuko", "trav_rensei", "trav_gendo", "trav_shizue", "trav_haruki",
         "trav_mitsue", "trav_tamotsu", "trav_sayo", "side_merchant", "side_priest", "side_servant")
WIDTH = (1.075, 1.045, 1.025, 1.045, 1., 1.045, 1.14, 1., 1., 1., 1.)
SCALE = np.array([table("native_chara/roster.json")[n]["proportions"] for n in ROLES])*.01125
LIFT = (-.0016, .00038, .00038, .00038, .0, .00038, .0, .00024, .00527, .00514, .00536)
PALM = (.04120, .03858, .04005, .03526, .03816, .03731, .03935, .03655, .03882, .03863, .03933)
N = 120


def cloth(folder):
    g = Mesh()
    dark, dye, hem, silk = (34,44,73), (43,65,108), (70,99,145), (180,206,214)
    # Quiet stripes of sashiko at either end. The unbroken flat surfaces
    # span the full load and both pairs of palms, including the shrine shot.
    g.box("ink", -.148, .148, -.010, -.006, -.078, .078, col=dark, faces="nsewtb")
    g.box("ink", -.148, .148, -.006, -.003, -.078, .078, col=hem)
    g.box("ink", -.148, .148, -.003, 0., -.078, .078, col=dye)
    for s in (-1, 1):
        g.tube("ink", (-.148,-.005,s*.075), (.148,-.005,s*.075), .004, 12, col=hem)
        g.tube("ink", (s*.145,-.005,-.076), (s*.145,-.005,.076), .004, 12, col=hem)
        for x in (.134,.141):
            for i in range(15):
                z = -.073+.010*i
                g.box("ink", s*x-.00083, s*x+.00083, -.0004, .00036, z, z+.006, col=silk, faces="t")
    art(folder, "island_cloth", g)


def parcel(f):
    offer = smooth(f, 1, 43)
    draw = smooth(f, 62, 105)
    return np.array([-.079*(1.-offer)+.077*draw, .882+.052*offer+.030*draw, 0.])


def wrist(i, f, s):
    # Between 43 and 62 the wrapped find is stationary and four hands
    # share its weight. The donor first lowers both palms, then withdraws.
    x, y, _ = parcel(f)
    sign = 1. if i < 8 else -1.
    rest = 1.-smooth(f, 0, 38) if i >= 8 else smooth(f, 63, 102)
    clear = 1.-smooth(f, 34, 43) if i >= 8 else smooth(f, 54, 62)
    grip = np.array([.413+sign*x-.165, y-PALM[i]-.044*clear, s*.049])
    home = np.array([.109, .716*SCALE[i,1]/.01125, s*.173])
    return grip+(home-grip)*rest+np.array([-.033, .005, s*.022])*sin(pi*rest), rest


def pose(i, f):
    parts, named = rig()
    width = WIDTH[i]
    size = SCALE[i]*[width, 1., width]
    world, goals = {}, {}
    row = []
    interested = smooth(f, 0, 41)-smooth(f, 70, 114)
    dip = smooth(f, 65, 85)-smooth(f, 85, 116)
    bend = .042+.162*interested+.054*dip
    glance = .255+.126*interested-.204*smooth(f, 38, 60)+.245*dip
    if i >= 8:
        glance += .211*smooth(f, 68, 111)
    for b in parts:
        n = b["name"]
        k = dict(b["keys"][2186])
        p = world.get(b["parent"], np.eye(4))
        if n in ("spine", "head"):
            rot = (local_matrix(k)@p)[:3,:3]@matrix(Z, -bend if n=="spine" else -glance)
            k["q"] = quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            s = 1 if n.endswith("F") else -1
            shoulder = (local_matrix(k)@p)[3,:3]
            target, rest = wrist(i, f, s)
            reach(b, named, shoulder, (target-LIFT[i]*Y)/size, goals, np.array([-.54,-.74,.48*s]))
        if n in goals:
            k["q"] = quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            s = 1 if n[-1 if n.startswith("hand") else -2]=="F" else -1
            rot = orientation([1., .07-.88*rest, 0.], [0., -s*(1.-rest), -rest])
            if n.startswith(FINGERS):
                curl = .035 if n.startswith("thumb") else .058+.086*rest
                rot = matrix(X,s*curl*int(n[-1]))@rot
            k["q"] = quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        world[b["id"]] = local_matrix(k)@p
        row.append(k)
    return row, {b["name"]:world[b["id"]] for b in parts}


def build(folder):
    cloth(folder)
    rows = (pose(i,f)[0] for i in range(len(ROLES)) for f in range(N))
    (folder/"island_return.mot").write_bytes(bank(rig()[0], rows))


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    build(out)
