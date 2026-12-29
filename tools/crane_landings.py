"""Native Crane shorelines. Run python tools/crane_landings.py PROJECT OUTPUT WATER_FORGE_EXE.

Read the shipped collision-aligned Kyuden terrain from the pack and generate
loose additions in OUTPUT (a separate project staging folder).
Map events, paths, water blockers and saved locations remain in the .bw files.
"""
from math import sin, cos, pi
from pathlib import Path
import io
import json
import re
import struct
import subprocess
import sys
import tempfile
import zlib

import numpy as np
from PIL import Image
from borders.mesh import Mesh, pm, smdl

PAINT = 'crane_junk_sailcloth'
HULL = 'nwa_hull'
WOOD = 'cvf_cedar'
DECK = 'nwa_wet_deck'
STONE = 'cvf_stone'
PAVE = 'rs1_detail_paving'
CLIFF = 'rs1_detail_rock'
CREAM = (252, 242, 212)
GOLD = (254, 177, 72)
INK = (26, 54, 88)
BLUE = (69, 139, 204)
ROPE = (166, 115, 70)


def sheet(m, mat, points, color, uv=None):
    m.quad(mat, points, uv, color)
    m.quad(mat, points[::-1], None if uv is None else uv[::-1], color)


def line(m, a, b, r, tint, sag=0., count=5):
    a, b = np.array(a), np.array(b)
    prev = a
    for t in np.linspace(0, 1, count + 1 if sag else 2)[1:]:
        pos = a * (1 - t) + b * t - (0, 4 * sag * t * (1 - t), 0)
        m.tube(PAINT, prev, pos, r, 5 if sag else 8, tint, caps=not sag)
        prev = pos


def tender():
    # White Wing's shallow-draft boat. Its mast occupies the old blocker,
    # but the yard is short and furled away from the shipmaster on shore.
    m = Mesh()
    def hull(t, y=0, w=1):
        sheer = .25 * max(0, -t)**5 + .55 * max(0, t)**4
        return (2.52*t + (.17*y*t if y < 0 else 0), y+sheer,
                w * 1.22 * (1-.30*t*t-.65*max(0, t)**4))

    strakes = [(-1.55,.48),(-1.07,.80),(-.92,.92),(-.78,.96),(-.60,1),
               (-.47,1),(-.30,1),(-.19,1),(-.15,1),(.015,.99),(.08,.985),(.14,.98)]
    colors = [INK, INK, (150,55,41), None, None, None, INK, GOLD, BLUE, INK, GOLD]
    ts = np.linspace(-1, 1, 27)
    for a, b in zip(ts,ts[1:]):
        floor = [hull(a,0,-.98),hull(a,0,.98),hull(b,0,.98),hull(b,0,-.98)]
        m.quad(DECK, floor, [(t*2,s) for t,s in ((a,0),(a,1),(b,1),(b,0))])
        for side in (-1,1):
            for i, ((lo, u),(hi, v)) in enumerate(zip(strakes,strakes[1:])):
                pts=[hull(a,lo,side*u),hull(b,lo,side*u),hull(b,hi,side*v),hull(a,hi,side*v)]
                uv=[(a*2,0),(b*2,0),(b*2,.33),(a*2,.33)]
                m.quad(PAINT if colors[i] else HULL,pts[::side],uv[::side],colors[i] or CREAM)
            line(m,hull(a,.15,side*.98),hull(b,.15,side*.98),.041,INK)
            line(m,hull(a,.18,side*.98),hull(b,.18,side*.98),.016,GOLD)
            if abs(a)>.68:
                line(m,hull(a,.36,side*.96),hull(b,.36,side*.96),.035,INK)
                line(m,hull(a,.14,side*.98),hull(a,.37,side*.96),.025,GOLD)
    for t in (-1,1):
        for (y,w),(h,v) in zip(strakes,strakes[1:]):
            sheet(m,HULL,[hull(t,y,-w),hull(t,y,w),hull(t,h,v),hull(t,h,-v)],CREAM)
        line(m,hull(t,.16,-.98),hull(t,.16,.98),.043,GOLD)
    line(m,(2.18,-1.14,0),(2.66,.97,0),.078,INK)
    line(m,(2.60,.77,0),(2.67,1.00,0),.085,GOLD)
    for s in (-1,1):
        line(m,(2.63,.88,0),hull(.65,.2,s),.018,ROPE,.07)
        for r,c,d in [(.115,GOLD,0),(.080,INK,.017),(.035,CREAM,.034)]:
            line(m,(2.11+d,.14,s*(.575+d)),(2.13+d,.14,s*(.601+d)),r,c)
        # Sweep oars and thole pins
        line(m,(-.5,.08,s*.52),(1.67,.27,s*.64),.031,ROPE)
        m.box(WOOD,1.27,1.71,.21,.27,s*.64-.095,s*.64+.095,1,faces='nsewtb')
    for x in (-1.9,-.48,.68,1.33):
        w=hull(x/2.52)[2]*.95
        m.box(WOOD,x-.115,x+.115,.08,.168,-w,w,1,faces='nsewtb')
    # Indigo rain hood on bent ribs at the stern, with a brass-bound edge.
    def arch(x,t):
        return x,.16+.79*sin(t),.86*cos(t)
    for j in range(14):
        a,b=j*pi/14,(j+1)*pi/14
        for x,x1,c in [(-2.03,-1.94,CREAM),(-1.94,-1.15,BLUE),(-1.15,-1.06,CREAM)]:
            sheet(m,PAINT,[arch(x,a),arch(x,b),arch(x1,b),arch(x1,a)],c)
        for x in (-2.05,-1.63,-1.04):
            line(m,arch(x,a),arch(x,b),.026,INK)
    for s in (-1,1):
        line(m,(-2.08,.16,s*.86),(-1.02,.16,s*.86),.035,GOLD)
    m.tube(WOOD,(.25,0,0),(.25,2.50,0),.069,10)
    for y in (.22,.36,1.88,2.23,2.52):
        line(m,(.25,y-.055,0),(.25,y,0),.078,GOLD)
    line(m,(.25,2.4,0),(-2.38,.49,0),.014,ROPE,.09)
    line(m,(.25,2.4,0),(2.48,.76,0),.014,ROPE,.08)
    # The lashed, rolled sail leaves the central view across the boat clear.
    def yard(t,y=0):
        return (.25+t*1.32,1.93+.21*t+y,-.12+.38*t)
    line(m,yard(-1.14),yard(1.14),.043,INK)
    for a,b in zip(ts,ts[1:]):
        line(m,yard(a,-.106),yard(b,-.106),.105+.013*cos(a*pi*5),CREAM)
    for t in (-.93,-.46,.08,.52,.94):
        line(m,yard(t-.026,-.106),yard(t+.026,-.106),.124,ROPE)
    for a,b in zip(ts[:12],ts[1:13]):
        def pennant(t,v):
            return .25+t+.99,2.52-v*.24*(-t)+.045*sin(t*8),.055*sin(t*9)
        sheet(m,PAINT,[pennant(a,0),pennant(b,0),pennant(b,1),pennant(a,1)],BLUE if a<-.25 else CREAM)
    for x in (-1.81,1.87):
        m.tube(WOOD,(x,-1.52,1.51),(x,.23,1.51),.098,9)
        line(m,(x,.06,1.51),(x,.16,1.51),.112,ROPE)
        line(m,(x,.12,1.51),hull(x/2.8,.2,.98),.026,ROPE,.09)
    return m


def water(m,x0,x1,z0,z1,y):
    # Same moving harbor water as the cove fort. Only the hidden inlet is higher.
    m.quad('cvf_harbor_00',[(x,y,z) for x,z in [(x0,z0),(x0,z1),(x1,z1),(x1,z0)]],
           [(x/7,z/7) for x,z in [(x0,z0),(x0,z1),(x1,z1),(x1,z0)]])


def landing(m,steps):
    # Stone coping and a low mooring platform aligned to the sea stairs.
    for x in (14.10,18.90):
        m.tube(WOOD,(x,.1,5.76),(x,2.19,5.76),.088,9)
        line(m,(x,2.006,5.76),(x,2.09,5.76),.10,ROPE)
    for x0,x1 in ((0,14),(19,71)) if steps else ((0,71),):
        m.box(CLIFF,x0,x1,0,1.98,5.98,6.15,2,(113,127,130))
        for i in range(3):
            for x in np.arange(x0-.4*(i%2),x1,1.13):
                top=2-.36*i
                m.box(STONE,max(x0,x),min(x+1.122,x1),top-.36,top,
                      5.87+.04*i+.016*sin(x*9),6.15,2,(242-16*i,241-11*i,233-8*i))
    if steps:
        for i in range(3):
            m.box(PAVE,14,19,.22,1+i*.5,6+i*.5,6.5+i*.5,1,(208,214,221))
        for x in (13.94,19.06):
            m.box(STONE,x-.09,x+.09,.18,2.07,5.88,7.2,1)


def ridge(m,x,z,w,d,y,tall):
    # A swept blue-tile roof, with alternating tile ridges and brass ridge ends.
    depth=d*.5+.49
    width=w*.5+.54
    for side in (-1,1):
        def tile(u,v):
            return (x+u*(width-.43*v), y+tall*(v**1.28)+.27*u**6*(1-.55*v),
                    z+side*depth*(1-v))
        us=np.linspace(-1,1,int(width*9)+1)
        for a,b in zip(us,us[1:]):
            for v in (0,.25,.5,.75):
                pts=[tile(a,v),tile(b,v),tile(b,v+.25),tile(a,v+.25)]
                uv=[(a*width,2*v),(b*width,2*v),(b*width,2*v+.5),(a*width,2*v+.5)]
                m.quad('cvf_roof',pts[::side],uv[::side])
                m.tube('cvf_blue',pts[0],pts[3],.034,5,(208,215,215),caps=False)
            line(m,tile(a,0),tile(b,0),.087,INK)
            line(m,np.array(tile(a,0))-(0,.064,0),np.array(tile(b,0))-(0,.064,0),.025,GOLD)
            line(m,tile(a,1),tile(b,1),.09,INK)
        for s in (-1,1):
            a,b=tile(s,0),tile(s,1)
            line(m,a,b,.074,INK)
            end=(b[0]+s*.24,b[1]+.16,b[2])
            line(m,b,end,.079,GOLD)
            for v in (0,.25,.5,.75):
                e,f=tile(s,v),tile(s,v+.25)
                pts=[e,f,(f[0],y-.18,f[2]),(e[0],y-.18,e[2])]
                sheet(m,'castle_rs1_crane_plaster',pts,CREAM)
        # Ceiling below the lowest row of tiles, facing into the portico.
        m.quad(WOOD,[(x-width,y-.05,z),(x+width,y-.05,z),
                     (x+width,y-.05,z+side*depth),(x-width,y-.05,z+side*depth)][::side],
               col=(132,121,115))
    # Close both gable ends. The roof is built independently of walkable terrain.
    for s in (-1,1):
        m.box(WOOD,x+s*w*.5-.05,x+s*w*.5+.05,y-.24,y+.09,z-d/2,z+d/2)


def hall(width,depth,kind):
    m=Mesh()
    w,d=width/2,depth/2
    shrine=kind=='shrine'
    temple=kind=='temple'
    face=-d
    wall='castle_rs1_crane_plaster' if kind!='inn' else 'cvf_warmwall'
    m.box(STONE,-w,w,-.14,.28,-d,d,1.9)
    m.box(WOOD,-w-.09,w+.09,.24,.40,-d-.09,d+.09,1.2)
    m.box(wall,-w,w,.39,3.03,-d,d,2.)
    for j in range(2 if temple else 1):
        hh=1.94*j
        a=w-.27*j
        b=d-.16*j
        if j: m.box(wall,-a,a,hh+1,hh+3.07,-b,b,2.)
        for s in (-1,1):
            m.box(WOOD,-a-.12,a+.12,hh+2.8,hh+3.06,s*b-.09,s*b+.09,1.2)
            for x in (-a,a):
                m.tube(WOOD,(x,.15,s*b),(x,hh+3.17,s*b),.112,10)
                line(m,(x,hh+2.63,s*b),(x,hh+2.77,s*b),.129,GOLD)
            for x in np.linspace(-a,a,7 if temple else 5)[1:-1]:
                m.box(WOOD,x-.056,x+.056,hh+(.32 if not j else 1.5),hh+2.91,s*b-.056,s*b+.056,1.)
        ridge(m,0,0,a*2,b*2,hh+3.08,1.55 if temple else 1.37)
    for s in (-1,1):
        # Sliding rails, windows and indigo half-curtains.
        xa,xb=sorted((s*.85,s*(w-.25)))
        m.box('cvf_paper',xa,xb,.85,2.28,face-.04,face,1.8)
        for xx in np.linspace(xa,xb,max(3,int((xb-xa)/.27))):
            m.box(WOOD,xx-.02,xx+.02,.82,2.3,face-.08,face-.04,.8)
        for h in (.81,1.38,1.96,2.26):
            m.box(WOOD,xa,xb,h,h+.043,face-.086,face-.035,1.)
        m.box(WOOD,.37*s-.355,.37*s+.355,.36,2.46,face-.09,face,1.3)
        for h in (.69,2.02):
            m.box(WOOD,.37*s-.37,.37*s+.37,h,h+.085,face-.12,face,1.)
        line(m,(s*.12,1.33,face-.09),(s*.12,1.33,face-.13),.048,GOLD)
        hue=(147,39,30) if shrine else BLUE if kind!='inn' else INK
        m.box(PAINT,.38*s-.368,.38*s+.368,1.92,2.67,face-.15,face-.13,1,hue)
        line(m,(.38*s,2.26,face-.153),(.38*s,2.26,face-.167),.135,CREAM)
        line(m,(.38*s,2.26,face-.17),(.38*s,2.26,face-.188),.094,hue)
        if not shrine:
            xx=s*(w-.36)
            line(m,(xx,2.27,face-.35),(xx,3.1,face-.35),.027,INK)
            line(m,(xx,1.91,face-.35),(xx,2.39,face-.35),.14,GOLD)
            for h in (1.9,2.36):line(m,(xx,h,face-.35),(xx,h+.049,face-.35),.152,INK)
    if temple:
        for x in np.linspace(-w+.1,w-.1,13):
            m.box(WOOD,x-.052,x+.052,3.65,4.69,face-.07,face+.06,1.)
        for h in (3.83,4.5):
            m.box(WOOD,-w,w,h,h+.085,face-.12,face+.04,1.)
    return m


def sun():
    m,sea=Mesh(),Mesh()
    water(sea,-2,73,-2,6.2,.91)
    landing(m,True)
    for a,b,z in ((0,14,6),(19,71,6),(14,19,7.5)):
        m.box('rs1_detail_meadow',a,b,.3,2,z,19,2.8,(159,191,123),faces='t')
    m.box('rs1_detail_meadow',0,71,.1,3,19,28,3,(125,162,94),faces='t')
    m.box(CLIFF,0,71,1.9,3,19,19.04,1.78,(151,144,122))
    for x in np.arange(0,71,.8):
        m.box(PAVE,x,min(71,x+.793),1.97,2.0156,8.5,11,1.8,(219,224,224))
        for z in (8.48,11):
            m.box(STONE,x,min(71,x+.79),1.96,2.024,z,z+.09,2)
    props=[['sun_sanctuary',21.75,2,17.25,1,0],['sun_main_hall',30.5,2,14.75,1,0],
           ['sun_charm_house',41,2,14.25,1,0],['sun_inn',50.25,2,14.25,1,0]]
    for x,z in [(23,11),(36,11),(45,11),(55,11),(19,16.5),(24,16.5)]:
        props.append(['court_stone_lantern',x,2,z,.69,0])
    for x in (21.75,30.5,41,50.25):
        top=16 if x<24 else 12.5
        m.box(PAVE,x-.85,x+.85,1.99,2.016,11.1,top,1.4)
    # Sea gate and shrine approach are on the same sightline as the prayer point.
    props.append(['sun_pilgrim_cedar_gate',21.75,1.97,14.25,.64,0])
    for i,x in enumerate(np.arange(1,71,2.77)):
        props.append(['smi_prop_cedar' if i%3 else 'capital_cherry',round(x,2),2.94,20.55+i%3,1+.08*(i%4),i*.74])
    for x,z in [(4,12),(9,7.8),(12,13.35),(16.6,14.4),(57,16.8),(61,17.5),(67.5,16.7)]:
        props.append(['capital_cherry' if x in (12,57) else 'smi_prop_matsu',x,1.97,z,1.05,x])
    for i,x in enumerate((7.4,11.6,13.1,16.1,17.1,23.6,24.1,25.2,35.65,37.3,45.2,46.45,54.2)):
        props.append(['bdt_boulder_scorp2v',x,1.83,13.78+.46*cos(i),.45+.22*sin(i),i])
        for s in (-1,1):
            props.append(['wind_grass',round(x+.36*s,2),1.98,round(13.5+.5*cos(i+s),2),.8,i])
    return m,sea,props


def rock(m,rng,x,y,z,w,h,d):
    # Weathered outcrops, broad stratified faces with uneven, broken edges.
    k=11
    theta=np.arange(k+1)*2*pi/k
    profile=rng.uniform(.73,1.21,k)
    profile=np.r_[profile,profile[0]]
    pos=[];cols=[];uv=[];tri=[]
    lean=rng.uniform(-.32,.32)
    tint=rng.uniform(.8,1.06)
    for row,(height,rad,light) in enumerate(((0,1,.59),(.21,1.01,.76),(.62,.91,.91),(.89,.8,1),(1,.54,1.03),(1.03,.03,1.02))):
        for j,a in enumerate(theta):
            r=rad*profile[j]*(1+.107*sin(row*1.22+3*a))
            pos.append((x+w*(r*cos(a)+lean*height),y+h*height*(1+.13*cos(2*a)),z+d*r*sin(a)))
            cols.append(np.array((171,168,155))*light*tint)
            uv.append((j/k*3.1,-height*h*.44))
            if row and j:
                i=row*(k+1)+j
                tri.extend([(i-k-2,i-1,i),(i-k-2,i,i-k-1)])
    m.tris(CLIFF,pos,tri,uv,cols)
    m.tris(CLIFF,pos[-k-1:],[(0,j+1,j) for j in range(1,k-1)],uv[-k-1:],cols[-k-1:])


def split_tread(m, rng, x, y, z):
    """Wear away the edges, keeping the tread at the walking plane."""
    joints = (z, z+rng.uniform(.71, 1.27), z+rng.uniform(1.76, 2.37), z+3)
    for front, back in zip(joints, joints[1:]):
        a, b, c, d = rng.uniform(.045, .169, 4)
        x0, x1 = x+.004, x+.995
        z0, z1 = front+.003, back-.003
        pts = np.array([(x0+a, z0), (x0, z0+a), (x0, z1-b), (x0+b, z1),
                        (x1-c, z1), (x1, z1-c), (x1, z0+d), (x1-d, z0)])
        top = np.c_[pts[:, 0], np.full(8, y), pts[:, 1]]
        center = np.mean(top, 0)
        top = center+(top-center)*rng.uniform(.884, .953, (8, 1))
        tint = rng.uniform(.93, 1.08) * np.array((214, 198, 167))
        m.tris(PAVE, top, [(0,j,j+1) for j in range(1,7)], top[:,[0,2]]/1.51, tint)
        mid = np.c_[pts[:, 0], y-rng.uniform(.035, .068, 8), pts[:, 1]]
        low = np.c_[pts[:, 0], np.full(8, y-.173), pts[:, 1]]
        for j in range(8):
            k = (j+1)%8
            u = np.linalg.norm(pts[j]-pts[k])
            m.quad(PAVE, [top[j], mid[j], mid[k], top[k]],
                   [(0,0),(0,.09),(u,.09),(u,0)], tint*.93)
            m.quad(CLIFF, [mid[j], low[j], low[k], mid[k]],
                   [(0,0),(0,.155),(u,.155),(u,0)], tint*.69)


def weather_sheen(m):
    """Broken stone skirting in front of the stair and the adjoining ledge."""
    rng = np.random.default_rng(2225)
    for i in range(6):
        x, z, y = 50+i, 14-.5*i, 2.5+.5*i
        split_tread(m,rng,x,y,z)
        for j in range(2):
            h = (y-2.12)*(.62 if j==0 else .84)
            rock(m,rng,x+.25+.47*j,1.88,z+.1,.47,h,.27+.12*j)
        for j in range(3):
            rock(m,rng,x+rng.uniform(.16,.85),1.93,z-.17,
                 rng.uniform(.1,.24),rng.uniform(.13,.27),.17)
    for x in np.arange(56.45,70,.91):
        face = 11.29 if x<57 else 10.82
        rock(m,rng,x,1.66,face,.71,rng.uniform(.93,1.57),.53)
        rock(m,rng,x,2.44,face+.28,.91,rng.uniform(1.29,1.91),.55)


def export_sheen(out):
    """Rebuild the island terrain alone. Water and props remain in the pack."""
    out.mkdir(exist_ok=True, parents=True)
    name = 'sheen_approach'
    m, _, _ = sheen()
    mats = list(m.parts)
    data, lo, hi = smdl(m, mats)
    (out/(name+'.mdl')).write_bytes(data)
    (out/(name+'.pm')).write_bytes(pm(name,lo,hi,[(k,.86,k+'.png') for k in mats]).encode())



def sheen():
    m,sea=Mesh(),Mesh()
    rng=np.random.default_rng(225)
    water(sea,-2,73,-2,6.25,.91)
    water(sea,42.96,49.04,14.96,17.05,1.45)
    props=[]
    # The flat strip carries the encounters. Split the rear edge around the
    # real tidal pool, leaving its west/east banks and submerged floor intact.
    sand='doji_tide_sand_coastal_daylight'
    for x0,x1,z0,z1,y in [(0,71,6,15,2),(0,43,15,17,2),(49,71,15,17,2),(43,49,15,17,1.22)]:
        x,z=np.meshgrid(np.linspace(x0,x1,int(x1-x0)+1),np.linspace(z0,z1,int(z1-z0)+1))
        pos=np.stack([x,np.full_like(x,y),z],-1).reshape(-1,3)
        n=x.shape[1]
        ids=np.arange(x.size).reshape(x.shape)[:-1,:-1].reshape(-1)
        tri=np.concatenate((np.c_[ids,ids+n,ids+1],np.c_[ids+1,ids+n,ids+n+1]))
        a,b=pos[:,0],pos[:,2]
        shade=1-.15*np.exp(-((b-6)/1.1)**2)-.16*np.exp(-((b-17)/1.38)**2)+.027*np.sin(a*2+b)
        m.tris(sand,pos,tri,pos[:,[0,2]]/4.,shade[:,None]*(254,254,254))
    m.box(CLIFF,0,71,1.5,5.5,17,28,3,(149,147,132))
    m.box(CLIFF,43,49,1.1,2,14.88,15,2)
    for x in (42.94,49.06):m.box(CLIFF,x-.06,x+.06,1.1,2,15,17,2)
    for i in range(25):
        x=i*3.04+rng.uniform(-.45,.45)
        # Large overlaid ledges with a low bank of talus, leaving the inlet open.
        if 54<x<61: continue
        pool=42<x<51
        for h in range(3):
            rock(m,rng,x+rng.uniform(-.85,.85),1.48+h*1.5,17.72+.13*h,
                 rng.uniform(2.05,3.57),rng.uniform(1.57,3.29),.96 if pool else rng.uniform(1.42,2.46))
        props.append(['smi_prop_matsu',round(x,2),5.44,19.8,round(rng.uniform(.75,1.32),2),i*1.33])
        if not pool:
            for _ in range(4):
                rock(m,rng,x+rng.uniform(-1.6,1.6),1.75,rng.uniform(15.92,16.6),
                     rng.uniform(.52,1.39),rng.uniform(.42,1.62),rng.uniform(.48,.98))
    for i,x in enumerate((13,15.6,18,22.5,27,31.5,36,40.5)):
        props.append(['smi_prop_matsu' if i%3 else 'bdt_matsu_own',x,1.94,
                      round(15.4+.4*cos(i),2),round(rng.uniform(.73,1.08),2),x])
    for x in (42.3,44.28,46.25,48.3):
        rock(m,rng,x,1.8,14.36,.56,.79+.16*sin(x*2),.47)
        props.append(['whk_tide_reeds',x+.17,1.42,15.28,1.04,x])
        props.append(['wind_grass',x-.34,1.97,14.57,.87,x])
    # Each of the six stone treads covers exactly two collision columns.
    for i in range(6):
        x,z,y=50+i,14-.5*i,2.5+.5*i
        m.box(CLIFF,x,x+1,1.24,y-.13,z,z+3,2,(156,148,135))
        rock(m,rng,x+.44,1.6,z+.335,.57,y-1.73,.43)
    for x,z in ((56,11.5),(57,11)):
        m.box(CLIFF,x,57 if x==56 else 71,1.25,5,z,14.5,2.65,(187,179,160))
    for x in np.arange(57.1,72,1.38):
        for j in range(2):
            rock(m,rng,x+.33*j,1.36+1.42*j,11.4,1.32,2.18,.96-.27*j)
        # Keep the dark entrance clear of the rear row of ledge caps.
        if x>61:
            rock(m,rng,x,1.34,14.14,.78,3.46,.65)
    for x in (51.5,53.4,54.8,55.83,56.32,58.7,60.4):
        z=13.8-(min(x,56)-50)*.5
        rock(m,rng,x,1.72,z,.82,rng.uniform(.78,1.37),.56)
        props.append(['wind_grass',x-.37,1.96,z-.24,.84,x])
    weather_sheen(m)
    # Shallow sloping beach outside the walking strip, leaving room for
    # the tender. Match the water line with small irregular ridges of foam.
    def coast(x,f):
        dock=np.clip(min(x-9,24-x)/4.4,0,1)
        dock=dock*dock*(3-2*dock)
        edge=3.19+.54*sin(x*.78)+.27*cos(x*1.83)
        return (x,2-1.31*f**1.36,6-f*((1-dock)*(6-edge)+dock*.12))
    for x in np.arange(0,71,.5):
        for a,b in ((0,.29),(.29,.63),(.63,1)):
            pts=[coast(x,a),coast(x+.5,a),coast(x+.5,b),coast(x,b)]
            m.quad(sand,pts,[(p[0]/4,p[2]/4-f*.16) for p,f in zip(pts,(a,a,b,b))],
                   [(217-56*f,216-46*f,216-40*f) for f in (a,a,b,b)])
    for x in (5,8,10.55,11.25,23.55,24.11,38.35,41.29,56.61,63):
        rock(m,rng,x,.48,3.38+.46*cos(x*2),.64+.28*sin(x*3),rng.uniform(.7,1.19),.65)
    # Short landing platform, level with the beach and the tender amidships.
    for j in range(23):
        x=14.2+.2*j
        m.box(DECK,x,x+.19,1.84,2,5.53,6.04+.05*cos(j),1.1,faces='nsewtb')
    for x in (14.1,15.35,17.65,18.9):
        m.tube(WOOD,(x,.08,5.7),(x,2.16,5.7),.09,9)
        line(m,(x,1.99,5.7),(x,2.08,5.7),.108,ROPE)
    for i in range(68):
        x=rng.uniform(.6,70)
        if 41<x<61:continue
        props.append(['wind_grass',round(x,2),1.975,round(rng.uniform(15.8,16.48),2),round(rng.uniform(.7,1.43),2),i*1.67])
    return m,sea,props


def packed(project,filename):
    folder=project/'rtpacks'
    spec=json.loads((folder/'active.json').read_bytes())
    pack,off,size,expanded,crc=spec['entries']['resource/native_environment/'+filename]
    with (folder/spec['generation']/pack).open('rb') as src:
        src.seek(off)
        raw=zlib.decompress(src.read(size))
    assert len(raw)==expanded and zlib.crc32(raw)==int(crc)%2**32
    return raw


def doji(project):
    # The little boat was meshed into the same wood group as Kyuden's gates.
    # Reindex just the survivors and keep the castle materials and UVs verbatim.
    prefix='resource/native_environment/m228_rs1_ground'
    raw=packed(project,'m228_rs1_ground.mdl')
    mat=(project/(prefix+'.pm')).read_bytes()
    assert raw[:4]==b'SMDL' and b'm228_rs1_ground.mdl' in mat
    attrs=[]
    o=14
    for _ in range(raw[9]):
        header=struct.unpack_from('>6BII',raw,o)
        o+=14
        n=header[7]*header[3]*{1:4,4:2,5:1}[header[1]]
        v=np.frombuffer(raw,'u1',n,o).reshape(header[7],-1)
        attrs.append((header,v))
        o+=n
    xyz=attrs[0][1].view('>f4')
    names=re.findall(rb'name = "(.*?)"',mat)
    assert raw[o:o+5]==bytes([0,0,0,0,len(names)])
    groups=[]
    o+=5
    for name in names:
        hdr=struct.unpack_from('>4BII',raw,o)
        assert hdr[:4]==(4,0,0,7)
        o+=12
        tris=np.frombuffer(raw,'>u4',hdr[5],o).reshape(-1,3)
        o+=hdr[4]+4
        if name.startswith(b'castle_rs1_crane_') and name.endswith((b'wood',b'floor',b'plaster')):
            x,y,z=xyz[tris].transpose(2,0,1)
            boat=((x>13.9)&(x<19.1)&(z>2.4)&(z<5.1)).all(1)
            if name.endswith(b'wood'):
                assert boat.sum()>=2792 and (z[~boat]>5.1).all()
                tris=tris[~boat]
            else:
                assert boat.all()
                mat,n=re.subn(rb'  \{\r?\n    name = "'+name+rb'"[^}]*\}\r?\n',b'',mat)
                assert n==1
                continue
        groups.append(tris)
    assert len(raw)-o==14 and len(groups)==6
    used,ix=np.unique(np.concatenate(groups).ravel(),return_inverse=True)
    out=bytearray(raw[:10])+struct.pack('>I',len(used)*attrs[0][0][4])
    for hdr,v in attrs:
        out+=struct.pack('>6BII',*hdr[:-1],len(used))+v[used].tobytes()
    out+=bytes(4)+bytes([len(groups)])
    for g in groups:
        ids=ix[:g.size].astype('>u4')
        ix=ix[g.size:]
        assert np.array_equal(used[ids],g.ravel())
        out+=struct.pack('>4BII',4,0,0,7,ids.nbytes,ids.size)+ids.tobytes()+bytes(4)
    # A distinct model name means packed copies cannot shadow the new mesh.
    return {'m228_rs1_ground.pm':mat.replace(b'm228_rs1_ground.mdl',b'doji_landing.mdl'),
            'doji_landing.mdl':bytes(out+raw[o:])}


def waves(project,forge,files):
    # Transfer the existing water extensions to the same shader and clock.
    env=project/'resource/native_environment'
    borders=json.loads((env/'borders.json').read_bytes())
    path='plugin/rokugan/RokuganWaterData.sk'
    rows=(project/path).read_bytes()
    for key,terrain,h in [('M223','sun_landing',20),('M225','sheen_landing',31)]:
        border=borders[key]
        w=border['m'].pop(1)
        assert w==['bdr_'+key+'_w',0,0,0,1,0] and 's' not in border
        border['s']=[w]
        with tempfile.TemporaryDirectory() as folder:
            tmp=Path(folder)
            for name in (w[0],border['m'][0][0]):
                model=re.search(r'modeldata = "([^"]+)"',(env/(name+'.pm')).read_text())[1]
                (tmp/(name+'.mdl')).write_bytes(packed(project,model))
            for name in (terrain,terrain+'_water'):
                (tmp/(name+'.mdl')).write_bytes(files[name+'.mdl'])
            job=[f'rect -24 -10 119 {h} 952',f'water {terrain}_water.mdl',f'water {w[0]}.mdl',
                 f'land {terrain}.mdl',f'land bdr_{key}.mdl']
            (tmp/'shore.txt').write_text('\n'.join(job),encoding='ascii')
            subprocess.run([str(forge.resolve()),'shore','bank.png','shore.txt'],cwd=tmp,check=True)
            buf=io.BytesIO()
            with Image.open(tmp/'bank.png') as mask:
                assert mask.size==(952,h*8)
                mask.convert('RGB').save(buf,format='WEBP',lossless=True,method=4)
            files['tex/nw_'+key+'.webp']=buf.getvalue()
        anchor=('\t["M%d"]'% (int(key[1:])+1)).encode()
        assert anchor in rows and key.encode() not in rows
        row='\t["%s"] = { kind = "sea", rect = [-24.000, -10.000, 119.000, %d.000] },\n'%(key,h)
        rows=rows.replace(anchor,row.encode()+anchor)
    files['borders.json']=json.dumps(borders,ensure_ascii=False,separators=(',',':')).encode()
    return {path:rows}


def build(project,forge):
    files=doji(project)
    def put(name,mesh):
        mats=list(mesh.parts)
        d,lo,hi=smdl(mesh,mats)
        files[name+'.mdl']=d
        files[name+'.pm']=pm(name,lo,hi,[(k,.86,k+'.png') for k in mats]).encode()
        print(name,mesh.count(),len(d))
    maps=json.loads((project/'resource/native_environment/index.json').read_bytes())
    assert 'M223' not in maps and 'terrain' not in maps['M225']
    assert maps['M228']['terrain']=='m228_rs1_ground'
    put('white_wing_tender',tender())
    for key,name,make in [('M223','sun_landing',sun),('M225','sheen_landing',sheen)]:
        ground,sea,props=make()
        put(name,ground)
        put(name+'_water',sea)
        entry=maps.setdefault(key,{'placements':[]})
        entry.update(terrain=name,water=name+'_water',hideStockScenery=True,
                     waterSequence={'prefix':'cvf_harbor_','frames':20,'seconds':12.6})
        entry['placements'].extend(props)
    for key,z in [('M223',4.25),('M225',4.25),('M228',3.75)]:
        maps[key]['placements'].append(['white_wing_tender',16.5,2.,z,1.,0.])
    for key,w,d,kind in [('sun_sanctuary',3.5,2.5,'shrine'),('sun_main_hall',9,4.5,'temple'),
                         ('sun_charm_house',6,3.5,'shop'),('sun_inn',6.5,3.5,'inn')]:
        put(key,hall(w,d,kind))
    files['index.json']=json.dumps(maps,ensure_ascii=False,indent=2).encode()
    result=waves(project,forge,files)
    result.update({'resource/native_environment/'+name:data for name,data in files.items()})
    return result


if __name__=='__main__':
    if sys.argv[1:2] == ['--steps']:
        export_sheen(Path(sys.argv[2]))
        sys.exit(0)
    project,out,forge=map(Path,sys.argv[1:])
    out.mkdir(parents=True,exist_ok=True)
    for name,data in build(project,forge).items():
        dest=out/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        if dest.exists() and dest.read_bytes()!=data:
            raise ValueError('Build into a fresh staging directory')
        dest.write_bytes(data)
