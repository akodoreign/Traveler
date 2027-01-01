"""Fit Ryuzoji's linen to his left wrist and Yachiko's ink to her actual cuff."""
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from drop_soup_motion import local_matrix, matrix, quaternion, smooth, unit
from foe_fidgets import motion_bytes
from human_fit import mesh, motion, skin
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from river_charge_assets import art
from ushimo_motion import hands

SCALE=.01125*np.array([[.982,.994,.982],[.979,.945,.979]])
FIX=[-1.,1.,1.]


def pose(parts,f,lady=False):
    # A locked left shoulder to wrist chain. His eyes follow her glance;
    # the other hand waves the question away. She barely shifts at all.
    named={b["name"]:b for b in parts}
    shift=smooth(f,7,30)-smooth(f,48,77)
    dip=smooth(f,32,65)-smooth(f,72,112)
    turn=smooth(f,79,119)
    world={}
    solve={}
    keys=[]
    for b in parts:
        n=b["name"]
        p=world.get(b["parent"],np.eye(4))
        key=dict(b["keys"][2186])
        if n=="head":
            yaw=.14*shift-.197*turn if lady else -.21*dip+.112*turn
            pitch=-.073-.146*dip if lady else -.052-.359*dip
            rot=(local_matrix(key)@p)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            key["q"]=quaternion(rot@np.linalg.inv(p[:3,:3]))
        if n.startswith("upper"):
            pos=(local_matrix(key)@p)[3,:3]
            if n=="upperF":
                goal=[16.5,75.2,6.5] if lady else [16.7,71.,3.8]
            elif lady:
                goal=[16.+.9*shift,69.5+1.1*shift,-5.5]
            else:
                goal=[8.+11.*shift,64.+14.*shift,-15.-3.*shift]
            hands(b,named,pos,np.array(goal),solve)
        if n in solve:key["q"]=quaternion((solve[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            side=n[-1] if n.startswith("hand") else n[-2]
            if side=="F":
                rot=orientation([.51,-.33,-.845] if not lady else [.12,-.15,-1.],[.914,-.1,.04])
            elif lady:
                rot=orientation([-.087,-.02,1.],[-.914,-.16,.0])
            else:
                rot=orientation([.42+.29*shift,-.93+1.4*shift,.14],[-.14,-.16,.96])
            if n.startswith(FINGERS):
                rot=matrix(X,.12*int(n[-1])*(1 if side=="F" else -1))@rot
            key["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(p[:3,:3]))
        world[b["id"]]=local_matrix(key)@p
        keys.append(key)
    return keys,{b["name"]:world[b["id"]] for b in parts}


def fitted(name,world,lady):
    source=mesh(name)[0]
    weights=source.weights()
    arm=sum(weights[:,source.bones.index(n)] for n in ("handF","foreF") if n in source.bones)
    points=skin(source.points,weights,source.bones,world)*SCALE[int(lady)]
    return source,points,arm


def frame_of_wrap(world):
    origin=world["handF"][3,:3]*SCALE[0]
    axis=unit(world["foreF"][3,:3]*SCALE[0]-origin)
    u=unit(np.cross(Y,axis))
    return origin,np.stack([axis,u,np.cross(axis,u)])


def bandage(world):
    # Four turns, with a millimeter overlap at the hem. The far end is
    # inside L_kamishimo. The other stops before the base of his thumb.
    g=Mesh()
    origin,axes=frame_of_wrap(world)
    for j in range(4):
        rings=[]
        hues=[]
        faces=[]
        for row,(ax,fat,tint) in enumerate(((0.,-.00035,162),(.0006,.0001,228),
                                             (.0016,.0004,237),(.007,.0005,222),(.008,0.,185))):
            for i in range(49):
                a=2*pi*i/48.
                h=.0081+.0065*j+ax+.0009*sin(a+.74*j)
                taper=max(0.,h-.019)
                # The radius is slightly proud on the thumb side.
                raised=.00112*max(0.,cos(a-.738))**6
                x=(.01261+.152*taper+fat+raised)*cos(a)+.00036
                y=(.01376+.174*taper+fat+raised)*sin(a)-.0006-.088*taper
                rings.append((h,x,y))
                t=tint+4*sin(13.*a+j)
                hues.append((t+4,t,t-17))
                if i and row:
                    n=row*49+i
                    faces.extend([(n-50,n-49,n),(n-50,n,n-1)])
        pts=origin+np.array(rings)@axes
        g.tris("ink",pts[:,[2,1,0]]*FIX,faces,[(0.,0.)]*len(rings),hues)
    return g


def stain(world):
    # Select the outer silk by its actual posed surface. Subdivide only
    # where the ink landed and lift it clear by half a millimeter.
    source,pts,arm=fitted("native_tailoring/L_grand",world,True)
    tri=np.concatenate(source.faces).astype(int).reshape(-1,3)
    x,y,z=pts[tri].mean(1).T
    region=(arm[tri].min(1)>.95)&(x>.179)&(abs(y-.8)<.047)&(abs(z-.122)<.038)
    patches=pts[tri[region]]
    for i in range(2):
        a,b,c=patches.transpose(1,0,2)
        d,e,f=(a+b)*.5,(b+c)*.5,(a+c)*.5
        patches=np.concatenate([np.stack(t,axis=1) for t in ((a,d,f),(d,b,e),(f,e,c),(d,e,f))])
    x,y,z=patches.mean(1).T
    t=z-.121+.36*(y-.799)
    main=(t/.0051)**2+((y-.799)/.0138)**2
    drop=((z-.134)/.0037)**2+((y-.774)/.0032)**2
    dot=((z-.112)/.0024)**2+((y-.824)/.0026)**2
    fringe=np.minimum(np.minimum(main,drop),dot)-.19*np.cos(z*1973.+y*1074.)
    keep=(fringe<1.24)&(x>.186)
    assert keep.sum()>32
    g=Mesh()
    for p,t in zip(patches[keep],fringe[keep]):
        q=(p+[.00067,0.,0.])[:,[2,1,0]]*FIX
        k=round(16+19*max(t,.0))
        g.tris("ink",q,[(0,1,2)],[(0.,0.)]*3,(k+5,k,k+27))
    return g


def build(root):
    dst=Path(root)/"resource/native_environment"
    dst.mkdir(exist_ok=True,parents=True)
    parts=motion("native_chara/town")
    tracks=[[] for _ in parts]
    for lady in (False,True):
        for f in range(128):
            keys,world=pose(parts,f,lady)
            if not f:
                if lady:art(dst,"sleeve_cipher",stain(world))
                else:art(dst,"sleeve_linen",bandage(world))
            for track,key in zip(tracks,keys):
                key["q"]=np.asarray(key["q"])
                if track and track[-1]["q"]@key["q"]<0:key["q"]=-key["q"]
                track.append(key)
    # 256..267 Ijako follows the cuff with her head, not her whole body.
    for f in range(12):
        for b,track in zip(parts,tracks):
            k=dict(b["keys"][2186])
            k["q"]=np.asarray(k["q"])
            if b["name"] in ("head","spine"):
                dip=-.216 if b["name"]=="head" else -.047
                k["q"]=quaternion(local_matrix(k)[:3,:3]@matrix(Z,dip*f/11.))
            if track[-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            track.append(k)
    (dst/"quiet_sleeve.mot").write_bytes(motion_bytes(parts,tracks))


if __name__=="__main__":
    build(sys.argv[1])
