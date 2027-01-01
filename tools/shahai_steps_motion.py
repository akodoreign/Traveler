"""The three treads of M411. The runner gives Shahai a hand down each drop."""
from math import cos, floor, pi, sin
from pathlib import Path
import sys

import numpy as np

from drop_soup_motion import aim, local_matrix, matrix, quaternion, smooth, unit
from foe_fidgets import motion_bytes
from human_fit import motion, table
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from root_walk import legs


BANK = "shahai_steps.mot"
STEP = 48
END = 3 * STEP
ROLES = ("side_shahai", "side_mirumotosentry")
# Local +X points down the stair (south), +Z east. The step at z9.5
# ends 13 cm beyond frame zero's root. Each landing is one metre deep.
ROOT = 9.63
GAP = .285


def arm(b,named,shoulder,wrist,out,helping):
    """Let the elbow hang, bending it behind the offered palm."""
    side = b["name"][-1]
    fore,hand = (named[j+side] for j in ("fore","hand"))
    upper = np.linalg.norm(fore["bind"][3,:3]-b["bind"][3,:3])
    lower = np.linalg.norm(hand["bind"][3,:3]-fore["bind"][3,:3])
    reach = wrist-shoulder
    length = min(np.linalg.norm(reach),upper+lower-.015)
    axis = unit(reach)
    projection = (upper*upper+length*length-lower*lower)/(2*length)
    sign = 1. if side=="F" else -1.
    guide = np.array([-.65,-1.,sign*.08]) if helping else np.array([-.8,-.25,sign*.39])
    bend = unit(guide-axis*(guide@axis))
    elbow = shoulder + axis*projection + bend*np.sqrt(upper**2-projection**2)
    out[b["name"]] = aim(b,fore,shoulder,elbow)
    out[fore["name"]] = aim(fore,hand,elbow,shoulder+axis*length)


def scale(role):
    return .01125 * np.array(table("native_chara/roster.json")[role]["proportions"])


def phase(f):
    s = f / STEP
    step = min(2, int(floor(s)))
    return s, s-step, 1 if step % 2 else -1


def stride(f, side, adult):
    """Ankle relative to the linearly travelling actor, before sole correction."""
    _, t, lead = phase(f)
    if side == lead:
        # Clear the nose before lowering a foot. That foot comes forward
        # again after the other plants on the flat part of the new tread.
        ahead = -.35 + .68*smooth(t, .01, .36) + .65*smooth(t, .71, 1.)
        lift = .083*sin(pi*smooth(t, .01, .44)) + .077*sin(pi*smooth(t, .71, 1.))
        drop = smooth(t, .275, .462 if adult else .490)
    else:
        # The taller escort keeps a foot on the tread a little longer.
        u = smooth(t, .324, .523) if adult else smooth(t, .288, .521)
        ahead = -.02 + .67*u
        lift = .032*sin(pi*u)
        drop = smooth(t, .397, .556) if adult else smooth(t, .373, .546)
    return np.array([ahead-t, lift+.5*(t-drop), .075*side])


def body(f, size):
    _, t, lead = phase(f)
    step = np.array([stride(f, side, size[1]>.01) for side in (-1,1)])
    # Move the weight from the outer lip to the lower landing. The
    # child's knee cannot reach the full 50 cm with both boots planted.
    drop = smooth(t, .270, .508)
    x = -.185 + t - .041*sin(2*pi*t)
    sway = .028*lead*cos(3*pi*t)
    y = (56.4+.93*sin(3*pi*t)**2)*size[1]+.5*(t-drop)
    y -= .024*sin(pi*smooth(t,.056,.305))+.043*sin(pi*smooth(t,.39,.615))
    for side, ankle in zip((-1,1),step):
        dx = (x-t-ankle[0])/size[0]
        dz = (sway-ankle[2])/size[2]+side*5.5
        cap = (8.48+max(0.,51.84**2-dx*dx-dz*dz)**.5)*size[1]+ankle[1]
        y = min(y, cap)
    return np.array([x-t,y,sway])


def pose(parts, f, girl):
    size = scale(ROLES[int(not girl)])
    inside = 1 if girl else -1
    s,t,lead = phase(f)
    root = body(f,size)
    base = body(f,scale(ROLES[1]))
    slope = matrix(X,-.42) @ matrix(Y,-.31)
    grip = np.array([0.,.015675*inside,-.054*inside]) @ slope
    cradle = base + np.array([.162,.098,inside*GAP]) + grip
    tilt = .084+.142*sin(pi*smooth(t, .15, .61))
    # A closed-mouth bob and small head tilt follow her quiet tune.
    nod = .054*sin(2*pi*s*2.31) if girl else .078*cos(pi*t*2.)
    turn = -.119*inside - (0. if girl else .27)*sin(pi*t)**2
    face = orientation([0.,0.,float(inside)], [0.,1.,0.]) @ matrix(X,-.097*inside) @ slope
    named = {b["name"]:b for b in parts}
    world, goals = {}, {}
    for b in parts:
        k = dict(b["keys"][2186])
        parent = world.get(b["parent"],np.eye(4))
        n = b["name"]
        if n in ("pelvis", "sheathed"):
            k["p"] = root / size
        if n in ("spine", "head"):
            rot = matrix(Z, -tilt if n=="spine" else nod+.057)
            if n=="head":
                rot = rot @ matrix(Y, turn) @ matrix(X, .048*inside*cos(2*pi*s))
            k["q"] = quaternion((local_matrix(k) @ parent)[:3,:3] @ rot @ parent[:3,:3].T)
        if n.startswith("thigh"):
            side = 1 if n.endswith("F") else -1
            p = stride(f,side,not girl)/size + Y*(6.467 if girl else 6.462)
            legs(b,named,(local_matrix(k) @ parent)[3,:3],p,goals,side,0.)
        if n.startswith("upper"):
            side = 1 if n.endswith("F") else -1
            hand = cradle if side==inside else root + size * np.array([
                4.+8.*lead*side*cos(3*pi*t), 3.15+1.65*sin(pi*t)**2,side*(16.5+4.*sin(pi*t)**2)])
            arm(b,named,(local_matrix(k) @ parent)[3,:3],hand/size,goals,side==inside)
        if n in goals:
            k["q"] = quaternion((goals[n] @ np.linalg.inv(parent))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            side = 1 if "F" in n else -1
            rot = face if side==inside else matrix(Z,.104-.123*lead*side*cos(3*pi*t))
            if n.startswith(FINGERS):
                curl = .08 if side==inside else .22
                rot = matrix(X,side*curl*int(n[-1])) @ rot
            k["q"] = quaternion(b["bind"][:3,:3] @ rot @ parent[:3,:3].T)
        world[b["id"]] = local_matrix(k) @ parent
        yield k


def descent():
    parts = motion("native_chara/town")
    tracks = [[] for b in parts]
    for girl in (True,False):
        for f in range(END+1):
            for row,k in zip(tracks,pose(parts,f,girl),strict=True):
                if row and np.dot(row[-1]["q"],k["q"])<0:k["q"]=-k["q"]
                row.append(k)
    return motion_bytes(parts,tracks)


def build(folder):
    target = Path(folder)/BANK
    target.parent.mkdir(exist_ok=True,parents=True)
    target.write_bytes(descent())
    return target


if __name__=="__main__":
    print(build(sys.argv[1]))
