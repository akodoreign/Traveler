"""Magonojo torch and mounted captain. Build in a private overlay only."""
from math import cos, pi, sin
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh, pm, smdl
from court_frames import TEX
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from foe_fidgets import motion_bytes
from human_fit import mesh, motion
from kitsuki_hands import FINGERS, X, Y, Z, orientation
from lion_wood import lathe
from payroll_props import precise
from quarry_motion import blend
from ushimo_motion import hands

RIDER=.01125*np.array([1.045,1.036,1.065])


def art(folder,name,g,fire=False):
    data,lo,hi=smdl(precise(g),["ink"])
    desc=pm(name,lo,hi,[("ink",.76,TEX["ink"])])
    if fire:
        desc=desc.replace("0xff000000","0xff930000")
    (folder/(name+".mdl")).write_bytes(data)
    (folder/(name+".pm")).write_bytes(desc.encode())


def lights(folder):
    beam=Mesh()
    pole=(131,66,28)
    brass=(217,153,64)
    soot=(38,26,29)
    lathe(beam,[(0.,-.18),(.017,-.18),(.017,.196),(.025,.204),(.041,.243),
                (.047,.264),(.049,.307),(.037,.337),(0.,.337)],
          [soot,pole,brass,soot,brass,(84,39,19),soot,(251,136,35)],16)
    for k in range(4):
        y=.267+.012*k
        beam.tube("ink",(0.,y,0.),(0.,y+.007,0.),.050,16,col=(191,104,48))
    for k in range(3):
        y=-.15+.01*k
        beam.tube("ink",(0.,y,0.),(0.,y+.006,0.),.020,16,col=brass)
    art(folder,"raid_torch",beam)

    flame=Mesh()
    for j,angle in enumerate((.0,1.89,3.16,4.61)):
        # Curl the smaller flames out and back around the heart of the fire.
        scale=(1.,.69,.62,.73)[j]
        spread=0. if j==0 else .046
        rings=[]
        colour=[]
        for k,(height,radius,dx,tint) in enumerate((
                (0.,.034,0.,(229,72,14)),(.043,.057,.012,(255,210,63)),
                (.116,.051,.027,(255,251,171)),(.191,.035,.009,(255,196,45)),
                (.244,.022,-.009,(255,107,18)),(.336,.001,.026,(255,66,10)))):
            for i in range(11):
                a=i*pi/5.
                x=radius*scale*cos(a)+(dx+spread)*cos(angle)
                z=radius*scale*sin(a)+(dx+spread)*sin(angle)
                rings.append((x,height*scale,z))
                colour.append(tint)
        faces=[]
        for j0 in range(5):
            for i in range(10):
                a=j0*11+i
                faces.extend([(a,a+11,a+1),(a+1,a+11,a+12)])
        flame.tris("ink",rings,faces,[(0.,0.)]*len(rings),colour)
    art(folder,"raid_flame",flame,True)


def ash(folder):
    # Small broken smudges over the upper cheeks. No edit to the shared
    # portrait, expressions or later appearances of the companion.
    source=mesh("native_human/side_gusai_modelled_portrait_face")[0]
    tri=np.concatenate(source.faces).astype(int).reshape(-1,3)
    x,y,z=source.points[tri].mean(1).T
    q=np.abs(z)
    p=(y-104.2-.27*(q-3.7))
    inside=((q-3.92)/1.23)**2+(p/.46)**2
    specks=((q-4.71)/.57)**2+((p+.72)/.22)**2
    mask=(x>2.5)&(np.minimum(inside,specks)<1.+.22*np.cos(42.*x))
    g=Mesh()
    for i in np.flatnonzero(mask):
        pts=(source.points[tri[i]]-[0.,97.,0.])*RIDER
        pts+=source.stream[1][tri[i]]*.0015
        pts=pts[:,[2,1,0]]*[-1.,1.,1.]
        tint=41+int(10.*np.sin(x[i]*9.+q[i]))
        g.tris("ink",pts,[[0,1,2]],[(0.,0.)]*3,(tint+13,tint+4,tint))
    assert mask.sum()>15
    art(folder,"raid_ash",g)


def rider(parts,f):
    moving=f>=75
    index=60+(f-75)%18 if moving else f%60
    lift=smooth(f,0,46)
    bob=sin(2*pi*(f-75)/18.) if moving else 0.
    # Held outside the horse's head on Gusai's right.
    wrist=np.array([16.+lift*3.,76.+lift*34.+1.32*bob,-25.5])
    turn=0. if moving else .285*smooth(f,11,43)
    named={b["name"]:b for b in parts}
    keys=[]
    gmat={}
    solve={}
    for b in parts:
        n=b["name"]
        parent=gmat.get(b["parent"],np.eye(4))
        base=b["keys"][index]
        k=blend(base,base,0.)
        if n=="head":
            grin=sin(pi*smooth(f,46,72))
            r=b["bind"][:3,:3]@matrix(Z,.105*grin-.082)@matrix(Y,turn)
            k["q"]=quaternion(r@np.linalg.inv(parent[:3,:3]))
        if n=="upperN":
            hands(b,named,(local_matrix(k)@parent)[3,:3],wrist,solve)
        if n in solve:
            k["q"]=quaternion((solve[n]@np.linalg.inv(parent))[:3,:3])
        if n=="handN" or (n.startswith(FINGERS) and n[-2]=="N"):
            r=orientation([1.,.0,.0],[0.,0.,1.])
            if n!="handN":
                curl=.198 if n.startswith("thumb") else .619
                r=matrix(X,-curl*int(n[-1]))@r
            k["q"]=quaternion(b["bind"][:3,:3]@r@np.linalg.inv(parent[:3,:3]))
        gmat[b["id"]]=local_matrix(k)@parent
        if n=="handN":
            error=float(np.linalg.norm((gmat[b["id"]][3,:3]-wrist)*RIDER))
        keys.append(k)
    return keys,error


def build(overlay):
    target=Path(overlay)/"resource/native_environment"
    target.mkdir(exist_ok=True,parents=True)
    lights(target)
    ash(target)
    parts=motion("native_chara/mini2")
    tracks=[[] for b in parts]
    errors=[]
    for f in range(93):
        pose,miss=rider(parts,f)
        errors.append((miss,f))
        for track,k in zip(tracks,pose):
            if track and track[-1]["q"]@k["q"]<0:
                k["q"]=-k["q"]
            track.append(k)
    print("wrist",max(errors))
    assert max(errors)[0]<.001
    (target/"raid_captain.mot").write_bytes(motion_bytes(parts,tracks))


if __name__=="__main__":
    build(sys.argv[1])
