"""Fitted barracks blankets, wrist marks and hand poses for the two brothers."""
from math import pi,sin,cos
from pathlib import Path
import sys
import numpy as np
from borders.mesh import Mesh
from broken_shrine_assets import orb
from chapel_cry_assets import hands
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from human_fit import motion,skin,mesh
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from river_charge_assets import art

H=np.array([.973,.964,.973])*.01125
# Traveler joint translations are widened after integration by the native rig.
S=np.array([1.005*1.045,.9265,1.035*1.045])*.01125


def tiltkey(k,parent,theta,yaw=0.):
    r=(local_matrix(k)@parent)[:3,:3]@matrix(Z,theta)@matrix(Y,yaw)
    k["q"]=quaternion((r@np.linalg.inv(parent[:3,:3]))/np.array(k["s"])[:,None])


def hojiki(parts,f):
    seated=f<76
    inhale=.5+.5*sin(f*.142)
    stem=2360 if seated else 2186
    openhand=smooth(f,104,131)-smooth(f,161,186)
    turn=smooth(f,81,102)
    world={};solved={}
    names={b["name"]:b for b in parts}
    row=[]
    for b in parts:
        name=b["name"];p=world.get(b["parent"],np.eye(4))
        k=dict(b["keys"][stem])
        if name=="pelvis" and not seated:
            tiltkey(k,p,.5*pi)
            k["p"]=np.array([0.,13.,0.])
        if name=="spine":
            tiltkey(k,p,-.176+.068*inhale if seated else .017+.011*inhale)
        if name=="head":
            if seated:tiltkey(k,p,-.297+.316*smooth(f,38.,74.),-.17)
            else:tiltkey(k,p,-.187-.044*turn,.31*turn)
        if name.startswith("upper"):
            shoulder=(local_matrix(k)@p)[3,:3]
            if name=="upperF":
                target=[18.,34.,4.] if seated else [-18.,21.,28.]
            else:target=[15.4,21.2,-15.] if seated else [-5.,12.,-20.]
            # Keep the off elbow low under the sleeve and the arm aligned
            # with the wrist as it comes to rest on the thigh.
            pole=-1.5 if seated and name=="upperN" else 0. if seated else .264
            hands(b,names,shoulder,np.array(target),solved,pole)
        if name in solved:k["q"]=quaternion((solved[name]@np.linalg.inv(p))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            side=name[-1] if name.startswith("hand") else name[-2]
            s=1 if side=="F" else -1
            palm=s>0
            d=([1.,.085,-.21] if seated else [1.,.03,.093]) if palm else ([1.,-.245,.05] if seated else [1.,-.221,.05])
            rot=orientation(d,[0.,-1.,0.] if palm or seated else [0.,0.,s])
            if name.startswith(FINGERS):
                # The long axis of the returned jade reaches the fingertips
                # sooner than the smaller river stone.
                curl=.067 if seated else .085+(.787 if f<160 else .396)*(1.-openhand)
                rot=matrix(X,curl*int(name[-1])*s)@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(p[:3,:3]))
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}

# One transfer at a time in the right hand. The left holds the sleeve open.
HOME=np.array([5.24,1.001,9.308])
PALM=np.array([4.918,1.7828,9.490])
JADE=np.array([4.918,1.791,9.490])
PLAIN=np.array([4.864,1.7902,9.267])
GO=np.array([4.864,1.787,9.205])
SLEEVE=np.array([5.083,1.785,9.302])
REST=np.array([5.062,1.649,9.491])
PATH=[(0,REST,.0),(19,PALM,.035),(23,PALM,0.),(50,PLAIN,.108),(55,PLAIN,.0),
      (76,SLEEVE,.12),(81,SLEEVE,.0),(107,JADE,.121),(112,JADE,0.),(135,REST,.037),
      (155,SLEEVE,.066),(160,SLEEVE,.0),(188,GO,.125),(192,GO,.0),(218,REST,.085)]
def target(f):
    for i in range(1,len(PATH)):
        n,b,h=PATH[i]
        if f<=n:
            m,a,_=PATH[i-1]
            t=smooth(f,m,n)
            return (1.-t)*a+t*b+[0.,h*sin(pi*t),0.]
    return REST


def shizue(parts,f):
    c=target(f)
    e=smooth(f,52,76)-smooth(f,81,100)+smooth(f,135,155)-smooth(f,160,178)
    reach=smooth(f,21,50)-smooth(f,55,75)+smooth(f,160,188)-smooth(f,192,216)
    world={};solved={}
    names={b["name"]:b for b in parts}
    row=[]
    for b in parts:
        name=b["name"];p=world.get(b["parent"],np.eye(4))
        k=dict(b["keys"][105])
        if name=="spine":tiltkey(k,p,-.098-.19*reach)
        if name=="head":tiltkey(k,p,.17+.211*reach,.18-.354*reach)
        if name.startswith("upper"):
            shoulder=(local_matrix(k)@p)[3,:3]
            if name=="upperN":
                lift=.0196+.00598*(smooth(f,55,76)-smooth(f,112,135))-.0022*smooth(f,135,155)
                dest=(c-HOME)*[-1.,1.,-1.]-[.078375,-lift,-.003135]
            else:
                dest=np.array([.182+.03*e,.687+.088*e,.14-.065*e])
            hands(b,names,shoulder,dest/S,solved,0.)
        if name in solved:k["q"]=quaternion((solved[name]@np.linalg.inv(p))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            side=name[-1] if name.startswith("hand") else name[-2]
            s=1 if side=="F" else -1
            rot=orientation([1.,0.,0.],[0.,-1.,0.]) if s<0 else orientation([1.,.12,.03],[0.,0.,1.])
            if name.startswith(FINGERS):
                rot=matrix(X,(.212 if s<0 else .109)*int(name[-1])*s)@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(p[:3,:3]))
        world[b["id"]]=local_matrix(k)@p
        row.append(k)
    return row,{b["name"]:world[b["id"]] for b in parts}


def abrasions(parts):
    # Keep the irregular red pressure marks on exposed skin, between cuff and
    # palm. Clip to the posed forearm triangles so the chain itself is gone.
    g=Mesh()
    _,N=hojiki(parts,76)
    body=mesh("native_human/side_hojiki")[0]
    pts=skin(body.points,body.weights(),body.bones,N)*H
    tri=np.concatenate(body.faces).astype(int).reshape(-1,3)
    for s in ("N","F"):
        wrist=N["hand"+s][3,:3]*H
        d=N["fore"+s][3,:3]*H-wrist
        d/=np.linalg.norm(d)
        a=(pts-wrist)@d
        radial=pts-wrist-a[:,None]*d
        r=np.linalg.norm(radial,axis=1)
        for face in tri[(a[tri].max(1)>.008)&(a[tri].min(1)<.025)&(r[tri].max(1)<.026)]:
            points=pts[face]+.00072*radial[face]/r[face,None]
            centre=radial[face].mean(0)
            if centre[1]<-.006:continue
            offset=.002*sin(180*centre[0]+270*centre[2])
            for low,high,tint in ((.009,.013,(168,67,45)),(.013,.018,(125,44,35)),(.018,.023,(186,83,53))):
                p=list(points)
                for edge,sign in ((low,1),(high,-1)):
                    clipped=[]
                    for i,b in enumerate(p):
                        c=p[i-1]
                        left=((c-wrist)@d-edge-offset)*sign
                        right=((b-wrist)@d-edge-offset)*sign
                        if (left<0)!=(right<0):clipped.append(c+(b-c)*left/(left-right))
                        if right>=0:clipped.append(b)
                    p=clipped
                for i in range(1,len(p)-1):
                    q=np.array([p[0],p[i],p[i+1]])[:,[2,1,0]]*[1.,1.,-1.]
                    g.tris("ink",q,[(0,1,2),(2,1,0)],[(0,0)]*3,col=tint)
    return g


def blanket(x,z):
    # A shallow fold on the near edge accepts both stones at y=1.781.
    u=abs(x-4.614)
    drape=smooth(u,.139,.418 if x<4.6 else .386)
    foot=smooth(z,8.521,8.681)
    top=1.889-.043*smooth(z,9.056,9.301)
    y=1.513+(top-1.513)*(1.-drape)*foot
    y+=.005*sin(70*u+4*z)+.004*cos(39*z-13*x)
    ledge=smooth(x,4.766,4.823)*(1.-smooth(x,4.908,5.0))*smooth(z,9.066,9.132)*(1.-smooth(z,9.301,9.352))
    return y+(1.781-y)*ledge


def bedding():
    g=Mesh()
    # The cream lower quilt folds back over the striped gold wool.
    for top in (False,True):
        n=49
        xs=np.linspace(4.061+top*.046,4.995-top*.008,n)
        zs=np.linspace(8.537-top*.012,9.419-top*.093,n)
        def corner(i,j):
            x=xs[i];z=zs[j]
            cap=.005*smooth(j,n-4,n-2)
            return (x,blanket(x,z)-.013*(1-top)+cap,z)
        for j in range(n-1):
            for i in range(n-1):
                tone=(220,191,139) if not top else (189,115,48)
                if j in (2,5,41,44) or i in (4,43):tone=(93,55,38) if top else (142,108,64)
                elif (i%9==1 or j%9==1) and top:tone=(210,146,68)
                g.quad("ink",[corner(i,j),corner(i,j+1),corner(i+1,j+1),corner(i+1,j)],col=tone)
        for i in range(n-1):
            a=corner(i,n-1);b=corner(i+1,n-1)
            az=1.531 if not top else a[1]-.02
            bz=1.531 if not top else b[1]-.02
            g.quad("ink",[(a[0],az,a[2]),(b[0],bz,b[2]),b,a],col=(99,70,44))
        for i in (0,n-1):
            for j in range(n-1):
                a=corner(i,j);b=corner(i,j+1)
                p=[a,b,(b[0],1.509,b[2]),(a[0],1.509,a[2])]
                g.quad("ink",p if i else p[::-1],col=(145,96,59))
    return g

def bank(parts,poses):
    tracks=[[] for _ in parts]
    for row in poses:
        for track,key in zip(tracks,row):
            key["q"]=np.asarray(key["q"])
            if track and track[-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            track.append(key)
    return motion_bytes(parts,tracks)


def build(root):
    dst=Path(root)/"resource/native_environment"
    dst.mkdir(parents=True,exist_ok=True)
    parts=motion("native_chara/town")
    rise=motion("native_environment/chapel_rite")
    (dst/"bunk_hojiki.mot").write_bytes(bank(parts,(hojiki(parts,i)[0] for i in range(190))))
    (dst/"bunk_exchange.mot").write_bytes(bank(rise,(shizue(rise,i)[0] for i in range(219))))
    art(dst,"bunk_marks",abrasions(parts))
    art(dst,"bunk_cover",bedding())
    stone=Mesh()
    orb(stone,0.,0.,0.,.013,.005,.013,(26,29,34),sides=24,rings=12)
    art(dst,"bunk_black",stone)


if __name__=="__main__":
    build(sys.argv[1])
