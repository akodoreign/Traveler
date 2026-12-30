"""Morishu's russet lacquer, torn braid and note. Dimensions in metres."""
from math import cos, sin, pi
from random import Random
from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import line
from payroll_props import box, plane, precise
from sariko_art import stroke, taper, movements
from drop_soup_motion import smooth
from quarry_motion import blend
from motfile import load
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from pathlib import Path
from tempfile import TemporaryDirectory

GOLD=(209,158,70)
INK=(47,39,32)
EDGE=(92,35,25)
SILK=(151,88,35)
SHEET=(241,222,173)


def case(lid=False):
    g=Mesh()
    a,b=(0.,.019) if lid else (-.092,0.)
    box(g,0.,(a+b)*.5,0.,.115,b-a,.052,EDGE)
    for side in (1,-1):
        g.tube('ink',(side*.0575,a,0.),(side*.0575,b,0.),.026,18,EDGE)
        g.tube('ink',(side*.083,a,0.),(side*.083,b,0.),.006,10,INK)
    for y in ([.002,.015] if lid else [-.004,-.053,-.088]):
        box(g,0.,y,0.,.12,.002,.053,GOLD)
    if lid:return g
    # Inlaid wild grasses under the moon, distinct from Sariko's white crane.
    for s in (1,-1):
        g.tube('ink',(.027,-.016,s*.026),(.027,-.016,s*.0268),.009,18,GOLD)
        for i in range(6):
            x=-.05+.011*i
            z=s*.0269
            tip=(x+.018+.009*sin(2*i),-.025+.01*sin(i),z)
            stroke(g,[(x,-.085,z),(x-.012,-.051,z),(x+.004,-.036,z),tip],GOLD,.001)
            line(g,tip,(tip[0]+.008,tip[1]-.002,z),.002,GOLD)
        # Two cut ends, with the individual fibres separating.
        p=(s*(.061 if s>0 else .036),.044 if s>0 else .066,s*.009)
        stroke(g,[(s*.081,-.005,0.),(s*.086,.049,0.),p],SILK,.0036)
        for i in range(4):
            x,y,z=p
            line(g,p,(x-s*(.006+.002*i),y+.004*i-.009,z+.002*i-.002),
                 .001,(201-i*16,141-i*14,73-i*8))
    return g


def paper(side):
    g=Mesh()
    x=side*.057
    # Fold marks meet at the shared hinge. Keep this note without a wax seal.
    box(g,x,0.,0.,.114,.002,.149,SHEET)
    for k in (-1,1):
        box(g,x,.0012,k*.025,.113,.0005,.0015,(202,176,135))
    rng=Random(129+side)
    for j in range(6):
        px=x+.045-.017*j
        n=3 if side<0 and j==5 else 8 if j%2 else 7
        for i in range(n):
            z=.061-i*.015
            q=.0035*rng.uniform(.4,1.)
            stroke(g,[(px-q,.0024,z),(px+q,.0024,z-.002),
                      (px+q*.4,.0024,z-.006),(px-q,.0024,z-.008)],INK,.0011)
            if rng.uniform(0,1)>.36:
                line(g,(px+.003,.0024,z-.004),(px-.003,.0024,z-.003),.001,INK)
    return g


def whetstone():
    g=Mesh()
    # The sharpening surface is worn low at its center. Chamfer the ends.
    def ring(i):
        x=(i-8)*.01
        h=.024+.012*(i/8.-1.)**2
        w=.033-(.004 if i in (0,16) else 0.)
        return [(x,0.,-w+.003),(x,.003,-w),(x,h-.004,-w),(x,h,-w+.004),
                (x,h,w-.004),(x,h-.004,w),(x,.003,w),(x,0.,w-.003)]
    for i in range(16):
        a,b=ring(i),ring(i+1)
        for j in range(8):
            k=(j+1)%8
            c=(157,154,137) if j==3 else (103,107,103) if j in (1,5) else (131,135,121)
            plane(g,[a[j],a[k],b[k],b[j]],c)
        for j in range(6):
            z=-.021+.008*j
            p=lambda r:(r[3][0],r[3][1]+.00056,z+.002*r[3][0])
            line(g,p(a),p(b),.0006,(184,180,163))
    plane(g,ring(0),(101,108,110))
    plane(g,ring(16),(101,108,110))
    return g


def shale():
    g=Mesh()
    rng=Random(337)
    sides=21
    rings=[]
    noise=[rng.uniform(.93,1.05) for i in range(sides)]
    for y,ratio,c in [(-.22,1.07,None),(-.036,1.,(76,79,73)),(-.009,.935,(91,90,83)),(0.,.846,(127,121,112))]:
        pts=[]
        for i in range(sides):
            a=i*2*pi/sides
            r=noise[i]*ratio
            pts.append((r*.34*cos(a),y,r*.367*sin(a)))
        if rings:
            prev=rings[-1]
            for i in range(sides):
                plane(g,[prev[i-1],prev[i],pts[i],pts[i-1]],c)
        rings.append(pts)
    plane(g,rings[-1],(147,142,127))
    for i in range(30):
        x,z=rng.uniform(-.16,.015),rng.uniform(.05,.155)
        line(g,(x,.0009,z),(x+rng.uniform(.04,.17),.0009,z+.044),
             rng.uniform(.0008,.0032),rng.choice([(102,96,92),(202,190,165)]))
    for i in range(63):
        a=rng.random()*2*pi
        x,z=.288*cos(a),.316*sin(a)
        color=rng.choice([(65,89,53),(88,110,60),(102,121,67),(92,108,52)])
        r=rng.uniform(.027,.064)
        taper(g,-.048,.008,r,r*.77,.71*r,.53*r,color,x,z)
        taper(g,.008,.02,.71*r,.53*r,.0008,.0008,color,x,z)
        for j in range(5):
            dx,dz=rng.uniform(-.012,.012),rng.uniform(-.012,.012)
            line(g,(x+dx,.013,z+dz),(x+2*dx,.029,z+2*dz),.002,color)
    return g


ART={'inro':case,'cap':lambda:case(True),'first':lambda:paper(-1),'last':lambda:paper(1),
     'stone':whetstone,'shale':shale}


def read_motion():
    # Keep the lowered arm from Sariko's planting motion, then bring both palms
    # together on the ascent and retain the separated hands for the paper.
    with TemporaryDirectory() as td:
        path=Path(td)/'cedar_read.mot'
        path.write_bytes(movements())
        parts=load(path)['parts']
    tracks=[]
    for bone in parts:
        base=bone['keys']
        track=[]
        for f in range(201):
            if f<=31:
                k=base[245+f]
            elif f<=79:
                k=blend(base[min(303,245+f)],base[70],smooth(f,36,79))
            elif f<=111:
                k=base[f-9]
            elif f<=138:
                k=blend(base[102],base[140],smooth(f,111,138))
            elif f<=176:
                k=base[f+2]
            else:
                k=base[178]
            k=blend(k,k,0.)
            if track and track[-1]['q']@k['q']<0:k['q']=-k['q']
            track.append(k)
        tracks.append(track)
    return motion_bytes(parts,tracks)


def files():
    return ['moss_read.mot']+['moss_'+tag+ext for tag in ART for ext in ('.mdl','.pm')]


def build(root):
    write(root/"moss_read.mot",read_motion())
    for tag,make in ART.items():
        save(root,'moss_'+tag,precise(make()))


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
