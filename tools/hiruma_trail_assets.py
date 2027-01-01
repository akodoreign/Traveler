"""Conforming stone relief, summit ruins and the scout's hand contacts."""
from functools import lru_cache
from math import sin,cos,pi
from pathlib import Path
import sys

import numpy as np

from borders.mesh import Mesh
from broken_shrine_assets import reach
from borrowed_body_assets import bank
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
import human_fit as h
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from river_charge_assets import art
from wall_rites_assets import rod,box

PARTS=h.motion("native_environment/vigil_steps")
KNEEL={p["name"]:p for p in h.motion("native_environment/heir_hands")}
BONES={p["name"]:p for p in PARTS}
SIZE=.01125*np.array(h.table("native_chara/roster.json")["trav_natsuko"]["proportions"])*[1.075,1.,1.075]
STONE=np.array([20.25,2.,9.25])
READ=np.array([20.119,2.043955,8.676])
PUSH=np.array([65.852,5.016955,23.17])
DIRS="ewnswwe"
ROW=.503
INK=(34,29,32)
CUT=(231,193,137)


def yaw(t):
    return np.array([[cos(t),0.,-sin(t)],[0.,1.,0.],[sin(t),0.,cos(t)]])


@lru_cache(None)
def faces():
    mesh=h.Mesh(h.read("resource/native_environment/scorp2_m_shadowlands_waymarker.mdl"))
    tri=(mesh.points@yaw(.13))[np.vstack(mesh.faces)]
    a,b,c=tri.transpose(1,0,2)
    v,w=b-a,c-a
    area=v[:,0]*w[:,1]-w[:,0]*v[:,1]
    ii=abs(area)>1.e-10
    return a[ii],v[ii],w[ii],area[ii]


@lru_cache(None)
def surface(x,y):
    a,v,w,d=faces()
    rx,ry=x-a[:,0],y-a[:,1]
    u=(rx*w[:,1]-ry*w[:,0])/d
    t=(ry*v[:,0]-rx*v[:,1])/d
    keep=(u>=0)&(t>=0)&(u+t<=1)
    return float(np.min((a[:,2]+u*v[:,2]+t*w[:,2])[keep]))


def glyphs():
    g=Mesh()
    def cut(points,r=.004):
        for (x,y),(u,v) in zip(points,points[1:]):
            n=1+int(np.hypot(u-x,v-y)/.011)
            a=None
            for j in range(n+1):
                b=np.array([x+(u-x)*j/n,y+(v-y)*j/n,0.])
                b[2]=surface(b[0],b[1])-.0017
                if a is not None:
                    rod(g,a,b,r*1.37,INK,6)
                    top=Y*r*.58-Z*r*.9
                    rod(g,a+top,b+top,r*.49,CUT,5)
                a=b
    # The crab carved above the seven arrowheads.
    def ring(x,y,w,h):
        cut([(x+w*cos(i*pi/18),y+h*sin(i*pi/18)) for i in range(37)])
    ring(0.,.689,.114,.114)
    ring(0.,.677,.051,.031)
    for s in (-1,1):
        cut([(s*.037,.69),(s*.075,.714),(s*.078,.747),(s*.042,.754),(s*.049,.737),(s*.033,.727),(s*.058,.714)],.005)
        for i in range(3):
            cut([(s*(.041-.011*i),.665-.008*i),(s*(.076-.011*i),.677-.017*i),
                 (s*(.097-.018*i),.65-.021*i)],.003)
        ring(s*.017,.719,.005,.005)
    for i,k in enumerate(DIRS):
        v={"e":(1,0),"w":(-1,0),"s":(0,-1),"n":(0,1)}[k]
        x,y=.054*(i-3),ROW
        def point(a,b=0.):
            return x+v[0]*a-v[1]*b,y+v[1]*a+v[0]*b
        cut([point(-.019),point(.017)])
        cut([point(0.,.014),point(.017),point(0.,-.014)])
    return g


def ruins():
    # A distant, broken bailey. A wedge of black earth ties the walls
    # into the bare, level summit past the two actual gate shrubs.
    g=Mesh()
    def layer(y,w,l,c,ox=0.,oz=0.,height=.2):
        box(g,ox,y+height/2,oz,w,height,l,c)
    for i in range(8):
        layer(.163*i,6.8-.376*i,9.9-.409*i,(64+2*i,51+2*i,55+2*i),.128*i,0.,.178)
    for j in range(18):
        for i in range((2,4,3,3,4,5,4,3,2,2,4,5,5,3,2,1,2,2)[j]):
            layer(1.27+i*.204,.468,.31,(107+3*(j%3),94+3*(i%2),89),-.45+.061*i,(j-8.5)*.325,.201)
    for x,z,h0,n,cap in [(0.,-1.68,2.12,2,False),(.7,-.46,1.666,3,True),(.22,1.1,2.23,2,False)]:
        for i in range(n):
            y=h0+i*.612
            w=1.482-.24*i
            layer(y,w*.78,w,(197,179,145),x,z,.554)
            layer(y+.404,w*.78+.036,w+.04,(87,55,40),x,z,.08)
            for j in (-1,0,1):
                layer(y+.203,.076,.124,(43,30,29),x-w*.388,z+j*.24,.168)
            for j in range(4):
                if i+1<n or cap or j<2:
                    layer(y+.54+j*.044,w*1.04-j*.123,w*1.28-j*.16,(55+j*5,60+j*5,69+j*5),x,z,.054)
            for s in (-1,1):
                a=(x-w*.51,y+.541,z+w*.433*s)
                b=(x-w*.524,y+.661,z+w*.68*s)
                rod(g,a,b,.042,(52,56,68),6)
    return g


def touch(f):
    # World coordinates of seven finger landings on the stone.
    u=sum(smooth(f,54+i*14,65+i*14) for i in range(6))
    x=.054*(u-3.)
    return STONE+[x,ROW-.033,surface(x,ROW-.033)]


def twig(s):
    vertex=2160 if s<0 else 1537
    mesh=h.Mesh(h.read("resource/native_environment/shadowlands_thorns.mdl"))
    return mesh.points[vertex]@yaw(.38*s)*1.18+[66.76,5.,23.25+s*.5]


TIPS={s:twig(s) for s in (-1,1)}


def pose(f):
    # 0..201 kneeling, 202..281 leaning into the branches, 282..321
    # releasing them, 322..382 sighting the broken battlements.
    stone=f<202
    approach=smooth(f,7.,51.)-smooth(f,153.,198.)
    draw=smooth(f,221.,279.)-smooth(f,306.,344.)
    spread=smooth(f,281.,319.)
    lean=.037*sin(f*.037)+((.082+.083*smooth(f,106.,133.))*approach if stone else .041+.263*draw)
    gaze=.235 if stone else .11+.134*draw-.352*smooth(f,312.,365.)
    turn=-.335 if stone else -.073*draw
    def wrist(s):
        if stone:
            w=np.array([.09,.446,.192*s])
            if s<0:
                p=touch(f)-READ
                dest=np.array([p[2]-.114,p[1]-.00695,-p[0]+.00365])
                w=w+(dest-w)*approach
            else:w+=np.array([.018,.017,.012])*approach
            return w,orientation([1.,-.283*(1.-approach),0.],Z),.137 if s>0 else .419
        w=np.array([.12,.822,.186*s])
        dest=TIPS[s]-PUSH-np.array([.114,.00664,.00358*s])
        dest+=np.array([-.042,-.014,.147*s])*spread
        w+=(dest-w)*draw
        return w,orientation([.782+.218*draw,-.849*(1.-draw),0.],Z),.20
    mat,goals,keys={},{},[]
    for b in PARTS:
        n=b["name"]
        k=dict(KNEEL[n]["keys"][0] if stone else b["keys"][374])
        parent=mat.get(b["parent"],np.eye(4))
        if n in ("spine","head"):
            rot=(local_matrix(k)@parent)[:3,:3]@matrix(Z,-(lean if n=="spine" else gaze))
            if n=="head":rot=rot@matrix(Y,turn)
            goals[n]=rot
        if n.startswith(("upper","hand")+FINGERS):
            s=1 if n[-2 if n.startswith(FINGERS) else -1]=="F" else -1
            target,rot,bend=wrist(s)
            if n.startswith("upper"):
                reach(b,BONES,(local_matrix(k)@parent)[3,:3],target/SIZE,goals,np.array([-.25,-.47,.72*s]))
            else:
                if n.startswith(FINGERS):
                    curl=.02 if n.startswith(("index","middle")) else .42 if n.startswith("thumb") else bend
                    rot=matrix(X,curl*s*int(n[-1]))@rot
                goals[n]=b["bind"][:3,:3]@rot
        if n in goals:
            k["q"]=quaternion(goals[n][:3,:3]@np.linalg.inv(parent[:3,:3]))
            if f==0 and k["q"][0]<0:k["q"]=-k["q"]
        mat[b["id"]]=local_matrix(k)@parent
        keys.append(k)
    return keys


def build(folder):
    folder.mkdir(exist_ok=True,parents=True)
    art(folder,"trail_cuts",glyphs())
    art(folder,"trail_ridge",ruins())
    (folder/"trail_seek.mot").write_bytes(bank(PARTS,(pose(i) for i in range(383))))


if __name__=="__main__":build(Path(sys.argv[1]))
