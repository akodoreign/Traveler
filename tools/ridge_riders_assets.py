"""Fitted Crane riding and waking poses, plus a drawn blade for the ride."""
from math import sin,pi
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach, unit
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from human_fit import motion
from kitsuki_hands import X,Y,Z
from moto_home_assets import ride
from river_charge_assets import art

RIDER="side_daidoji_general"
RECOVER=78
END=92


def blade():
    # The centre of the wrapped grip follows the right palm. The blade
    # curves very slightly away from the edge and narrows at its point.
    g=Mesh()
    tube=lambda a,b,r,t:g.tube("ink",(a,0.,0.),(b,0.,0.),r,12,col=t)
    indigo=(16,27,47)
    gilt=(200,139,52)
    tube(-.135,.066,.0128,indigo)
    tube(-.142,-.129,.014,gilt)
    tube(.044,.065,.014,gilt)
    for i in range(11):
        u=-.131+i*.016
        tube(u,u+.009,.0139,(38,69,93))
    tube(.057,.064,.038,(47,28,18))
    tube(.059,.062,.039,gilt)
    tube(.064,.092,.014,gilt)
    def sample(i,c):
        t=i/31.
        x=.082+.679*t
        y=.017*t*t
        taper=1.-.16*t-.81*smooth(i,28.,31.)
        return x,y+[0.,.014,0.,-.016][c]*taper,[.003,0.,-.003,0.][c]*taper
    for i in range(31):
        for j in range(4):
            k=(j+1)%4
            g.quad("ink",[sample(i,j),sample(i+1,j),sample(i+1,k),sample(i,k)],
                   col=(129,163,193) if j<2 else (236,246,248))
    return g


def rows(parts):
    named={p["name"]:p for p in parts}
    for f in range(78):
        src,world=ride(parts,f)
        # Preserve the canter, seat and rein hand. Reach wide of the
        # horse's ears with the sword hand and hold a high guard.
        changes={}
        shoulder=world["upperN"][3,:3]
        wrist=world["handN"][3,:3]+[.7,8.7,-16.]
        reach(named["upperN"],named,shoulder,wrist,changes,np.array([-.45,-1.,-.42]))
        axis=unit(np.array([.445+.043*sin(f*pi/9.),.918,-.22]))
        y=unit(np.cross(axis,np.array([0.,0.,1.])))
        # The near arm inherits a reflected axis from the collar. Only
        # the relative rotation in the wrist track may be a quaternion.
        x=np.cross(axis,y)
        hand=np.stack([x,y,axis])
        assert np.linalg.det(hand)<-.999
        row=[]
        for bone,key in zip(parts,src,strict=True):
            name=bone["name"]
            if name in changes:
                parent=changes.get("upperN") if name=="foreN" else world["collarN"]
                key=dict(key,q=quaternion((changes[name]@np.linalg.inv(parent))[:3,:3]))
            if name=="handN":
                key=dict(key,q=quaternion(hand@changes["foreN"][:3,:3].T))
            row.append(key)
        yield row
    # The men now stand on the turf, without mounts or raised weapons.
    rest={b["name"]:b for b in motion("native_chara/town")}
    for f in range(END+1):
        look=smooth(f,12,46)
        straighten=smooth(f,26,65)
        row=[];world={}
        for b in parts:
            name=b["name"]
            k=rest[name]["keys"][2186]
            parent=world.get(b["parent"],np.eye(4))
            if name in ("spine","head"):
                if name=="spine":r=matrix(Z,-.231*(1.-straighten))
                else:
                    r=matrix(Z,-.178+.265*look-.196*smooth(f,62,91))
                    r=r@matrix(Y,.384*look-.759*smooth(f,51,84))
                local=(local_matrix(k)@parent)[:3,:3]@r@np.linalg.inv(parent[:3,:3])
                k=dict(k,q=quaternion(local))
            world[b["id"]]=local_matrix(k)@parent
            row.append(dict(k))
        yield row


def build(dst):
    dst.mkdir(exist_ok=True,parents=True)
    parts=motion("native_chara/mini2")
    (dst/"ridge_iron.mot").write_bytes(bank(parts,rows(parts)))
    art(dst,"ridge_katana",blade())


if __name__=="__main__":
    build(Path(sys.argv[1]))
