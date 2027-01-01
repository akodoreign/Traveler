"""Clerk, quartermaster and courtier wrists fitted to the existing island cloth.

The traveler and the priest already use the corresponding island poses.
Both banks follow the same parcel curve through the 19-frame handoff.
"""
from math import pi, sin
from pathlib import Path
import sys

import numpy as np
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from human_fit import table
from island_return_assets import parcel, N
from kitsuki_hands import X, Y, Z, FINGERS, orientation

BANK = "native_environment/castle_return"
ROLES = ("side_clerk", "side_gatekeeper", "side_courtier")
SCALE = np.array([table("native_chara/roster.json")[n]["proportions"] for n in ROLES])*.01125
LIFT = (.00507, .00515, .00526)
PALM = (.03834, .03880, .03877)


def wrist(i, f, s):
    x, y, _ = parcel(f)
    rest = 1.-smooth(f, 0, 38)
    clear = 1.-smooth(f, 34, 43)
    grip = np.array([.413-x-.165, y-PALM[i]-.044*clear, s*.049])
    home = np.array([.109, .716*SCALE[i,1]/.01125, s*.173])
    return grip+(home-grip)*rest+np.array([-.033, .005, s*.022])*sin(pi*rest), rest


def pose(i, f):
    parts, named = rig()
    size = SCALE[i]
    world, goals = {}, {}
    row = []
    interested = smooth(f, 0, 41)-smooth(f, 70, 114)
    dip = smooth(f, 65, 85)-smooth(f, 85, 116)
    bend = .042+.162*interested+.054*dip
    glance = .255+.126*interested-.204*smooth(f, 38, 60)+.245*dip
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
    rows = (pose(i,f)[0] for i in range(len(ROLES)) for f in range(N))
    (folder/"castle_return.mot").write_bytes(bank(rig()[0], rows))


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    build(out)
