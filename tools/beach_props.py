"""Weathered truce colours, short paired sticks and the cleft in the cove."""
from math import cos, pi, sin
from random import Random

from borders.mesh import Mesh, pm, smdl
from court_frames import PROJECT, TEX
from hoshi_roofs import write
from fallen_maps_props import disk, line
from payroll_props import box, plane, precise

BARK=(102,62,31)
EBONY=(52,32,23)
BRASS=(201,149,67)
FERRULE=(76,66,59)
JUTE=(181,141,86)
JADE=(45,100,83)


def flag():
    g=Mesh()
    line(g,(0,-.81,0),(0,1.49,0),.022,BARK)
    line(g,(0,1.43,0),(0,1.51,0),.027,BRASS)
    for z in (-.799,-.13,.17,.739,1.31):
        line(g,(0,z,0),(0,z+.058,0),.024,JUTE)
    # Two seams and a weighted hem follow the folds on both sides.
    colours=[(217,208,188),(255,253,242),(250,247,229),(250,248,231),
             (255,252,240),(251,246,232),(215,205,180)]
    steps=[0.,.021,.19,.4,.6,.81,.963,1.]
    def cloth(u,v):
        fold=.079*sin(u*9.4+.31*v)+u*.04*sin(u*14.-2.1*v)
        return (.018+.953*u-.052*v*u,1.398-.622*v-.047*u-.036*sin(u*pi)+fold*.244,
                fold+.27*u)
    for i in range(14):
        u,v=i/14,(i+1)/14
        for a,b,c in zip(steps,steps[1:],colours):
            plane(g,[cloth(u,a),cloth(u,b),cloth(v,b),cloth(v,a)],c)
    for z in (.787,1.371):
        line(g,(0,z,-.014),(-.10,z-.049,-.021),.009,(239,231,200))
    return g


def haft():
    g=Mesh()
    line(g,(0,-.17,0),(0,.17,0),.021,EBONY)
    for y in (-.171,.150,-.102,.083):
        line(g,(0,y,0),(0,y+.025,0),.0227,BRASS)
    for i in range(6):
        y=-.082+.028*i
        line(g,(0,y,0),(0,y+.021,0),.023,JADE)
    return g


def link():
    g=Mesh()
    for side in (-1.,1.):
        line(g,(side*.012,-.01,0),(side*.012,.01,0),.004,FERRULE)
        for t in (-1.,1.):
            line(g,(side*.012,t*.01,0),(0,t*.019,0),.004,BRASS)
    return g


def footprints():
    g=Mesh()
    for i,x in enumerate((-.61,-.288,-.20,.067,.025,.168)):
        z=-1.89+.413*i
        disk(g,x,.003,z,.063,.136,(168,117,64))
        disk(g,x,.005,z,.056,.108,(136,94,56))
        disk(g,x+.008,.005,z-.097,.049,.042,(119,85,51))
    return g


def cut():
    g=Mesh()
    # The frame backs into the rough face. Negative z points toward the beach.
    # Opening and revetment span the long narrow strip of shallow water.
    box(g,0.,1.08,-.088,1.56,2.16,.073,(21,17,14))
    box(g,0.,2.09,.051,2.006,.16,.63,EBONY)
    for x in (-.8,.8):
        box(g,x,1.02,-.189,.158,2.18,.201,EBONY)
        box(g,x,1.01,-.296,.097,2.07,.019,BARK)
        for y in (.08,1.89):
            box(g,x,y,-.193,.201,.155,.258,FERRULE)
            box(g,x,y,-.326,.039,.037,.018,BRASS)
    box(g,0.,2.096,-.18,2.04,.164,.224,BARK)
    box(g,0.,2.202,-.176,2.19,.057,.336,EBONY)
    box(g,0.,.02,-.221,1.67,.083,.456,(126,113,96))
    for x in (-.6,.6):
        line(g,(x,.034,-.27),(x,.017,-2.58),.059,EBONY)
    for i in range(10):
        z=-.483-.222*i
        box(g,.011*sin(i),.038,z,1.31+.02*cos(i),.064,.207,
            [(117,83,51),(141,104,68),(132,94,60)][i%3])
        for x in (-.573,.573):disk(g,x,.073,z,.014,.014,FERRULE)
    gen=Random(225)
    def rock(cx,cy,cz,rx,ry,rz):
        rings=[]
        for j,(dy,k) in enumerate([(-.94,.60),(-.52,.97),(.44,1.),(.96,.62)]):
            ring=[]
            for n in range(8):
                a=n*.25*pi+.31
                t=gen.uniform(.82,1.13)*k
                ring.append((cx+rx*cos(a)*t, cy+ry*(dy+gen.uniform(-.104,.104)), cz+rz*sin(a)*t))
            rings.append(ring)
        def facet(a,b,c):
            shade=gen.randint(-9,11)
            tri=[a,b,c]
            uv=[(x*.41+z*.12,y*.44+z*.18) for x,y,z in tri]
            g.tris("shore",tri,[(0,1,2)],uv,(154+shade,149+shade,142+shade))
        for hi,lo in zip(rings[1:],rings):
            for j in range(8):
                facet(lo[j-1],hi[j-1],lo[j])
                facet(lo[j],hi[j-1],hi[j])
        for j in range(8):
            facet(rings[-1][j],rings[-1][j-1],(cx,cy+ry,cz))
    for side in (-1.,1.):
        for i in range(5):
            width=gen.uniform(.324,.454)
            rock(side*(.81+width),.21+i*.449,.054,width,.316,.46)
        rock(side*1.316,.139,-.33,.52,.39,.56)
        rock(side*1.04,.191,-.543,.223,.251,.278)
        rock(side*1.634,.11,-.45,.308,.192,.378)
    for j in (-1,0,1):
        rock(j*.73,2.36,.107,.56,.303,.43)
    return g


def leaf():
    g=Mesh()
    for i in range(10):
        x=(i-4.5)*.142
        box(g,x,.99,0.,.138,1.99,.066,
            [(120,71,36),(111,63,31),(130,81,44),(118,72,43)][i%4])
        line(g,(x-.04,.038,-.035),(x-.035,1.97,-.035),.004,(147,92,57))
    for y in (.13,1.858):
        box(g,0.,y,-.063,1.412,.116,.067,EBONY)
        for i in range(5):disk(g,(i-2)*.286,y+.057,-.082,.013,.013,BRASS)
    for x in (-.58,.58):
        box(g,x,.926,-.128,.081,.261,.128,FERRULE)
    box(g,0.,.935,-.128,1.66,.134,.082,(136,81,39))
    for x in (-.58,.58):box(g,x,.935,-.188,.044,.201,.047,BRASS)
    return g


def build(root):
    textures={**TEX,"shore":"rs1_detail_rock.png"}
    for name,draw in (("white",flag),("stick",haft),("link",link),("trail",footprints),
                      ("cleft",cut),("gate",leaf)):
        obj=precise(draw())
        tag="sandflag_"+name
        keys=list(obj.parts)
        body,lo,hi=smdl(obj,keys)
        materials=[]
        for key in keys:
            path=root/"tex"/textures[key]
            if not path.is_file():
                raise FileNotFoundError(path)
            materials.append((key,.9,textures[key]))
        write(root/(tag+".mdl"),body)
        write(root/(tag+".pm"),pm(tag,lo,hi,materials).encode())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
