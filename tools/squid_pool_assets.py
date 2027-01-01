"""Charm bench and two local veils of light fitted to the shrine's tide pool."""
import io
from math import cos,pi,sin
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from borders.mesh import Mesh,pm,smdl
from broken_shrine_assets import orb,rod
from court_frames import TEX
from human_fit import mesh
from payroll_props import box,plane,precise

IVORY=(222,201,154)
BONE=(165,144,109)
PAPER=(189,154,104)
SEA=(32,70,76)
GOLD=(192,117,46)
INK=(12,17,19)
BRICK=(139,43,22)
BAMBOO=(98,57,32)
SEA_LEVEL=1.0791015625


def stroke(g,a,b,width,tint):
    x,z=a
    u,v=b
    d=np.hypot(x-u,z-v)
    dx,dz=(v-z)*width/d,(x-u)*width/d
    plane(g,[(a,.0046,b) for a,b in ((x-dx,z-dz),(x+dx,z+dz),(u+dx,v+dz),(u-dx,v-dz))],tint)


def workshop(g):
    # The coordinates below are in metres on the rolled parchment.
    # Carved fishbone charms, a fresh binding and a template still in ink.
    for i in range(12):
        x=-.257+.004*cos(.43*i)
        z=-.103+.015*i
        y=.008+.002*sin(pi*i/11)
        orb(g,x,y,z,.009,y-.0004,.009,IVORY)
        if not 1<i<11:continue
        for s in (-1,1):
            reach=.051*sin(pi*(i-1)/11)
            rod(g,(x,y,z),(x+s*reach,y-.001,z-.022),.0026,BONE)
            rod(g,(x+s*reach,y-.001,z-.022),(x+s*(reach+.003),.003,z-.028),.0019,IVORY)
    for x in (-.181,-.147):
        rod(g,(x,.005,-.116),(x-.013,.005,-.016),.0043,IVORY)
        for u,z in ((x,-.116),(x-.013,-.016)):
            orb(g,u,.0066,z,.008,.006,.007,BONE)
    # Two brushes. The wet brush tip rests on a folded cloth.
    box(g,.125,.0026,-.098,.069,.004,.050,SEA)
    for i in (0,1):
        x=.108+.031*i
        handle=lambda z:(x+(z+.036)*(.08 if i else -.076),.009,z)
        rod(g,handle(-.06),handle(.103),.006,BAMBOO)
        rod(g,handle(.083),handle(.108),.0064,INK)
        rod(g,handle(-.069),handle(-.046),.0068,INK)
        rod(g,handle(-.057),handle(-.053),.007,GOLD)
        for j,sz in enumerate((.007,.006,.0045,.0027)):
            u,y,z=handle(-.072-j*.006)
            orb(g,u,.010,z,sz,.0035,.006,INK if i else BONE)
    # An inkstone, ink well and seal.
    box(g,-.094,.006,.063,.117,.011,.093,SEA)
    box(g,-.095,.012,.063,.099,.002,.080,INK)
    for i in range(15):
        a,b=i*pi/7.5,(i+1)*pi/7.5
        pt=lambda t:(-.111+.031*cos(t),.014,.064+.03*sin(t))
        rod(g,pt(a),pt(b),.0024,(45,61,55))
    orb(g,-.111,.014,.064,.029,.002,.029,(4,8,11))
    orb(g,-.124,.016,.066,.003,.0009,.01,(84,93,80))
    box(g,-.059,.021,.064,.018,.015,.048,BRICK)
    for i in range(3):
        x=-.114+.067*i
        z=-.132+.012*i
        box(g,x,.0018,z+.057,.051,.0028,.114,PAPER if i else IVORY)
        stroke(g,(x-.016,z+.088),(x+.016,z+.088),.0021,BRICK)
        stroke(g,(x,z+.025),(x,z+.091),.0017,INK)
        for side in (-1.,1.):
            for k in range(3):
                y=z+.043+.014*k
                stroke(g,(x,y),(x+.014*side,y-.011),.0017,INK)
        if i:
            orb(g,x,.004,z+.098,.003,.002,.003,INK)
            rod(g,(x,.006,z+.097),(x+.022,.005,z+.157),.0015,BRICK)
            rod(g,(x+.022,.005,z+.157),(x+.019,.005,z+.177),.0016,BRICK)
        else:
            orb(g,x,.005,z+.015,.006,.001,.006,BRICK)
    # Frayed ties just beside the scroll.
    for x in (-.059,-.052,-.047):
        rod(g,(x,.005,-.087),(x+.007,.005,-.132),.0011,GOLD)


def veil(g):
    # Use only the first two pools, and never the drowned shrine to the south.
    pts=mesh("native_environment/m226_white_squid_tide_v5")[0].points
    for quad in pts.reshape(-1,4,3):
        if quad[:,2].min()>13.:continue
        g.tris("ink",[(x-39.5,0.,z-8.75) for x,y,z in quad],
               [(0,2,1),(0,3,2)],[((x-35.5)/8.,(z-6.)/5.5) for x,y,z in quad])


def swell(g):
    g.tris("ink",[(-.5,0.,-.5),(.5,0.,-.5),(.5,0.,.5),(-.5,0.,.5)],
           [(0,2,1),(0,3,2)],[(0,0),(1,0),(1,1),(0,1)])


def tide_falloff(x,z):
    # Leave the detached pocket by the lantern unlit. Fade into the original
    # water before reaching the stone banks, including their inside corners.
    # Measure from outer edges only to avoid seams between adjacent quads.
    cells=set()
    for quad in mesh("native_environment/m226_white_squid_tide_v5")[0].points.reshape(-1,4,3):
        if quad[:,2].min()>13.:continue
        a,b=np.rint(quad[:,::2].min(axis=0)*2).astype(int)
        c,d=np.rint(quad[:,::2].max(axis=0)*2).astype(int)
        cells.update((i,j) for i in range(a,c) for j in range(b,d))
    cells.remove((77,13))
    light=np.zeros_like(x,dtype=bool)
    dist2=np.full_like(x,2.)
    for i,j in sorted(cells):
        u,v=i*.5,j*.5
        light|=(x>=u)&(x<=u+.5)&(z>=v)&(z<=v+.5)
        for dx,dz in ((-1,0),(1,0),(0,-1),(0,1)):
            if (i+dx,j+dz) in cells:continue
            a=x-u-.25*(1+dx)
            b=z-v-.25*(1+dz)
            if dx:b-=np.clip(b,-.25,.25)
            else:a-=np.clip(a,-.25,.25)
            dist2=np.minimum(dist2,a*a+b*b)
    t=np.clip((np.sqrt(dist2)-.085)/.47,0.,1.)
    return light*t*t*(3.-2.*t)


def field(kind):
    # Retain the original animated water through the light and the passing form.
    z,x=np.mgrid[-1.:1.:384j,-1.:1.:512j]
    noise=.49*np.sin(21*x+8*z+.9*np.cos(36*z))+.51*np.cos(12*z+.71*np.sin(58*x+36*z))
    ripples=.5+.5*np.cos(92*z+3.2*noise+6.*np.sin(6.*x))
    if kind=="veil":
        v=(.72+.09*noise+.13*ripples)*tide_falloff(39.5+4.*x,8.75+2.75*z)
    else:
        # Only a segment of the submerged animal catches light. Do not give
        # it a face or name it before the party reaches the inner sanctum.
        def spot(cx,cz,rx,rz):
            d=((x-cx)/rx)**2+((z-cz)/rz)**2
            return np.clip(1.14-d+.087*noise,0.,1.)
        v=spot(-.12,-.06,.76,.56)
        for n in range(4):
            t= -.44 + .18*n + .131*np.sin(4.9*x+n*1.57)+.028*noise
            v=np.maximum(v,.82*np.exp(-((z-t)/.089)**2)*np.exp(-((x-.476)/.251)**4))
        v*=np.clip((1.-np.abs(z))*5.,0.,1.)*np.clip((1.-np.abs(x))*9.,0.,1.)*(.75+.11*noise+.18*ripples)
    rgba=np.full((*v.shape,4),255,np.uint8)
    rgba[:,:,3]=np.rint(255*np.clip(v,0.,1.)).astype(np.uint8)
    buf=io.BytesIO()
    Image.fromarray(rgba).save(buf,format="PNG",compress_level=9)
    return buf.getvalue()


def assets():
    for kind,make in (("kit",workshop),("veil",veil),("swell",swell)):
        name="squid_"+kind
        g=Mesh()
        make(g)
        data,lo,hi=smdl(precise(g),list(g.parts))
        yield name+".mdl",data
        if kind!="kit":
            texture=name+".png"
            yield "tex/"+texture,field(kind)
        else:texture=TEX["ink"]
        yield name+".pm",pm(name,lo,hi,[("ink",.8,texture)]).encode()


if __name__=="__main__":
    folder=Path(sys.argv[1])
    for name,data in assets():
        p=folder/name
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
        print(name,len(data))
