"""Hiruma's two-handed Void plunge. Build from the unmodified shared yari bank."""
from pathlib import Path
import sys
import numpy as np

from drop_soup_motion import local_matrix, matrix, quaternion, smooth, unit
from foe_fidgets import motion_bytes
from human_fit import frame, motion
from quarry_motion import blend
from ushimo_motion import hands

SOURCE = "native_chara/spear_void"
BANK = "resource/native_chara/razor_dive.mot"
HIT = 34
Z = np.array([0., 0., 1.])


def shaft(f):
    # Rig units, X forward. Tuck the butt outside the face as the wrists roll.
    # One fixed purchase at 34-38. Release, reach back and draw on the retreat.
    path = [(0, 11, 74, -11, 18), (10, 14, 72, -10, 14),
            (18, 25, 99, -7, -25), (26, 29, 101, -6, -65),
            (30, 32, 96, -5, -67), (34, 39, 73, -4, -68),
            (38, 39, 73, -4, -68), (44, 11, 83, -11, -15),
            (48, 6, 87, -10, 55), (56, 12, 74, -11, 18)]
    for a,b in zip(path,path[1:]):
        if f <= b[0]:
            t = smooth(f,a[0],b[0])
            x,y,z,angle = np.array(a[1:])*(1-t) + np.array(b[1:])*t
            axis = unit(np.array([np.cos(np.radians(angle)), np.sin(np.radians(angle)), .066]))
            side = unit(np.cross([0.,1.,0.],axis))
            return np.stack([side,axis,np.cross(axis,side)]),np.array([x,y,z])
    raise ValueError(f)


def generate():
    parts = motion(SOURCE)
    named = {p["name"]: p for p in parts}
    rest = frame(SOURCE,0)
    tracks = [[] for p in parts]
    errors = []
    for f in range(61):
        weight = smooth(f,0,9)*(1-smooth(f,49,56))
        tuck = smooth(f,11,21)*(1-smooth(f,39,49))
        pose,goals = {},{}
        if weight:
            axes,grip = shaft(f)
        for p,track in zip(parts,tracks):
            name = p["name"]
            key = p["keys"][f]
            parent = pose.get(p["parent"],np.eye(4))
            local = local_matrix(key)
            world = local @ parent
            if weight:
                target = dict(key)
                if name == "weapon":
                    target["p"] = grip
                    target["q"] = quaternion(-axes)
                elif name.startswith(("upper","fore","hand")):
                    side = name[-1]
                    wrist = "hand"+side
                    if name.startswith("upper"):
                        # Transfer both closed grips through the same rigid shaft frame.
                        orient = rest[wrist][:3,:3] @ np.linalg.inv(rest["weapon"][:3,:3]) @ axes
                        offset = np.array([-1.41,2.81,-.70]) @ orient
                        at = grip + (-14.96 if side=="N" else 1.83)*axes[1] - offset
                        hands(p,named,world[3,:3],at,goals)
                        goals[wrist] = np.eye(4)
                        goals[wrist][:3,:3] = orient
                        goals[wrist][3,:3] = at
                    target["q"] = quaternion(goals[name][:3,:3] @ np.linalg.inv(parent[:3,:3]))
                elif name.startswith(("thigh","shin","foot")) or name in ("neck","head"):
                    angle = {"thighF":.64,"shinF":-.17,"footF":-.2,
                             "thighN":.20,"shinN":-.72,"footN":-.77,
                             "neck":-.15,"head":-.26}[name]
                    basis = frame(SOURCE,f)[name][:3,:3] @ matrix(Z,angle*tuck)
                    target["q"] = quaternion((basis @ np.linalg.inv(parent[:3,:3])) / np.array(key["s"])[:,None])
                elif name.startswith(("thumb","index","middle","ring","little")):
                    target = p["keys"][0]
                key = blend(key,target,weight)
            else:
                key = dict(key)
            if track and np.dot(key["q"],track[-1]["q"]) < 0:
                key["q"] = -np.array(key["q"])
            track.append(key)
            pose[p["id"]] = local_matrix(key) @ parent
            if weight == 1 and name.startswith("hand"):
                errors.append((np.linalg.norm(pose[p["id"]][3,:3]-goals[name][3,:3]),f,name))
    assert max(errors)[0] < .15, max(errors)
    return motion_bytes(parts,tracks)


if __name__ == "__main__":
    out = Path(sys.argv[1])/BANK
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(generate())
