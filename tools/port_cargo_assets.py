"""Two hands under either handle as provisions go aboard the White Wing."""
from math import sin, cos, pi
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh
from borrowed_body_assets import bank
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from human_fit import motion
from kitsuki_hands import X, Y, Z, FINGERS, orientation
from river_charge_assets import art
from ushimo_motion import hands
from valley_hands import turn

# The stern ramp crosses the hull at x19.5. The inboard stack straddles
# the last gangplank slat, so its two rows of feet have different lengths.
DECK = 2.0078125
BOARD = 2.078125
COUNT = 151
ROLES = ("side_porter","side_sailor")
SCALES = .01125*np.array([[1.04,.964,1.04],[.973,.97,.973]])
ORIGINS = np.array([[19.207, BOARD+.004649, 4.492], [20.388,DECK+.004678,4.492]])
STOW = np.array([19.941, DECK+.697,4.492])
LEDGE = .091
WOOD = (129,67,30)
PLANK = (185,113,54)
IRON = (41,46,51)
BRASS = (218,155,72)
CORD = (231,192,114)
INDIGO = (43,79,102)


def cargo(f):
    lift = smooth(f,8,49)
    take = smooth(f,74,120)
    return STOW+np.array([-.347+.176*lift+.171*take,.054+.149*lift-.203*take,0.])


def arm(f,j,side):
    # Local X is forward and -Z the actor's right. Both bearers face into
    # the crate, with each thumb along the outer edge of the end batten.
    sign = 1. if side=="N" else -1.
    hold = smooth(f,17,48)-smooth(f,120,150) if j else 1.-smooth(f,62,94)
    pivot = cargo(max(48,f) if j else min(62,f))
    forward = abs(pivot[0]-ORIGINS[j,0])-.151
    drop = .02739 if j else .02722
    center = np.array([forward,pivot[1]-ORIGINS[j,1]+LEDGE-drop,-sign*.109])
    wait = np.array([.093,.677,-sign*.211])
    rest = orientation([.45,-.86,-.066*sign],[0.,0.,1.])
    palm = orientation([1.,.127,0.],[0.,sign,0.])
    pos = wait+(center-wait)*hold
    # Move below the handle before withdrawing, then separate the wrists.
    pos += sin(pi*hold)*np.array([-.013,-.026 if j and f>120 else -.063,-sign*.042])
    return pos,turn(rest,palm,hold),.128+.099*hold,hold


def pose(parts,f,j):
    scale = SCALES[j]
    named = {b["name"]:b for b in parts}
    binds = {b["id"]:b["bind"] for b in parts}
    mat,goals = {},{}
    target,angles = {},{}
    for side in ("N","F"):
        p,rot,curl,hold = arm(f,j,side)
        target[side] = p/scale-np.array([0.,-5.,0.])@rot
        angles[side] = rot,curl
    lift = smooth(f,8,49)
    take = smooth(f,74,120)
    look = smooth(f,10,42)
    end = smooth(f,121,149)
    if j:
        dip = .037+.292*look-.189*take-.060*end
        nod = .187-.124*look+.054*take+.087*end
    else:
        dip = .103+.173*lift-.216*smooth(f,65,103)
        nod = .177-.139*lift+.109*smooth(f,66,97)
    keys=[]
    for b in parts:
        name=b["name"]
        parent=mat.get(b["parent"],np.eye(4))
        loc=b["bind"]@np.linalg.inv(binds.get(b["parent"],np.eye(4)))
        sc=np.sign(b["keys"][0]["s"])
        k=dict(p=loc[3,:3].copy(),s=sc,q=quaternion(loc[:3,:3]/sc[:,None]))
        if name in ("spine","head"):
            pitch = -dip if name=="spine" else -nod
            rot=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)
            k["q"]=quaternion(rot@np.linalg.inv(parent[:3,:3]))
        if name.startswith("upper"):
            hands(b,named,(local_matrix(k)@parent)[3,:3],target[name[-1]],goals)
        if name in goals:
            k["q"]=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            s=name[-1] if name.startswith("hand") else name[-2]
            rot,curl=angles[s]
            if name.startswith(FINGERS):
                if name.startswith("thumb"):curl=.086
                rot=matrix(X,(-1. if s=="N" else 1.)*curl*int(name[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        mat[b["id"]]=local_matrix(k)@parent
        keys.append(k)
    miss=max(np.linalg.norm((mat[named["hand"+s]["id"]][3,:3]-target[s])*scale) for s in target)
    return keys,{b["name"]:mat[b["id"]] for b in parts},miss


def box(g,x,y,z,w,h,d,col):
    g.box("ink",x-w/2,x+w/2,y,y+h,z-d/2,z+d/2,col=col,faces="nsewtb")


def load():
    g=Mesh()
    # A narrow foot leaves the two open ledges clear even on the stack.
    box(g,0.,0.,0.,.198,.176,.33,WOOD)
    box(g,0.,.008,0.,.202,.024,.34,IRON)
    for sign in (-1,1):
        box(g,.142*sign,LEDGE,0.,.102,.028,.339,BRASS)
        box(g,.137*sign,LEDGE+.024,0.,.104,.092,.339,WOOD)
        for z in (-.124,.124):
            g.tube("ink",(.187*sign,.143,z),(.196*sign,.143,z),.009,8,col=BRASS)
    for i in range(3):
        box(g,0.,.102+i*.047,0.,.343,.046,.354,(PLANK,WOOD,PLANK)[i])
    box(g,0.,.236,0.,.366,.025,.37,INDIGO)
    for z in (-.118,.118):
        box(g,0.,.26,z,.344,.011,.109,PLANK)
    box(g,0.,.26,0.,.344,.011,.121,PLANK)
    for x in (-.066,.066):
        for dx in (-.005,.005):
            for sign in (-1,1):
                g.tube("ink",(x+dx,.009,.179*sign),(x+dx,.27,.186*sign),.006,7,col=CORD)
            g.tube("ink",(x+dx,.27,-.186),(x+dx,.27,.186),.006,7,col=CORD)
    box(g,0.,.087,0.,.09,.115,.362,INDIGO)
    for s in (-1.,1.):
        for dx in (-.017,.017):
            g.tube("ink",(dx*1.52,.169,.183*s),(.0,.132,.183*s),.006,6,col=CORD)
    return g


def stand():
    g=Mesh()
    for sign in (-1.,1.):
        for z in (-.121,.121):
            y=BOARD-DECK if sign<0. else 0.
            box(g,sign*.084,y,z,.04,.220-y,.05,WOOD)
    for i in range(2):
        y=.172+.2625*i
        box(g,0.,y,0.,.189,.244,.323,PLANK)
        for s in (-1.,1.):
            box(g,.075*s,y,0.,.022,.255,.336,INDIGO)
            box(g,0.,y+.127+.094*s,0.,.203,.018,.329,WOOD)
        box(g,0.,y+.2435,0.,.21,.019,.344,IRON)
    return g


def build(out):
    out.mkdir(parents=True,exist_ok=True)
    parts=motion("native_chara/town")
    rows=[]
    for j,role in enumerate(ROLES):
        errors=[]
        for f in range(COUNT):
            keys,_,err=pose(parts,f,j)
            errors.append(err)
            rows.append(keys)
        print(role, max(errors), np.argmax(errors))
        assert max(errors)<.0002
    (out/"port_lift.mot").write_bytes(bank(parts,rows))
    for name,m in (("port_lading",load()), ("port_load_stand",stand())):
        art(out,name,m)


if __name__=="__main__":
    build(Path(sys.argv[1]))
