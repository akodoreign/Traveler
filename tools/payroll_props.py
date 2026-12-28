"""Native Crane port miniatures, folding hull, ink signatures and a pay roll."""
from math import cos, sin, pi
from random import Random

from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import line


BLUE, GOLD, SEAL = (17,60,104), (197,119,38), (174,39,28)
PAPER, WHITE, TEA = (237,201,138), (255,238,193), (205,149,78)
INK, WOOD, DARK = (21,24,36), (125,68,42), (55,30,25)


def box(g,x,y,z,w,h,d,c):
    g.box("ink",x-w/2,x+w/2,y-h/2,y+h/2,z-d/2,z+d/2,col=c,faces="nsewtb")


def plane(g,points,c):
    # The viewer sees both sides of the paper when it folds.
    for indices in (list(range(len(points))),list(reversed(range(len(points))))):
        g.tris("ink", [points[i] for i in indices],
               [(0,i,i+1) for i in range(1,len(points)-1)],[(.5,.5)]*len(points), c)


def mark(g,x,y,z,size,hull=False):
    def p(u,v,b=0):
        if hull:
            return x+u*size,y+v*size,z-b*size
        return x+u*size,y+b*size,z+v*size

    def pen(c,w,points,b=0):
        for a,t in zip(points,points[1:]):
            line(g,p(*a,b),p(*t,b),w*size,c)

    def oval(u,v,rx,ry,c,b):
        plane(g,[p(u+rx*cos(i*pi/9),v+ry*sin(i*pi/9),b) for i in range(18)],c)

    plane(g,[p(-.15,.0),p(-.65,.27),p(-.57,-.04),p(-.68,-.32)],BLUE)
    plane(g,[p(-.22,.09),p(-.25,.30),p(.25,.13)],BLUE)
    oval(.05,-.035,.414,.213,BLUE,.001)
    pen(BLUE,.022,[(.409,-.032),(.507,-.066),(.417,-.078)])
    pen(WHITE,.015,[(.145,.145),(.117,.033),(.143,-.131),(.218,-.199)],.012)
    pen(WHITE,.014,[(-.18,.045),(-.008,-.104),(-.176,-.137)],.012)
    oval(.282,.002,.067,.067,WHITE,.023)
    oval(.298,.006,.033,.041,INK,.033)
    for i in range(2):
        oval(.569+.092*i,.006+.101*i,.042-.01*i,.042-.01*i,BLUE,.015)
    # A single ink stroke peeks under a flap and leads to the hat.
    pen(INK,.022,[(.071,.111),(.057,.266),(.158,.366)],.019)
    plane(g,[p(-.234,.324,.006),p(.153,.624,.006),p(.525,.324,.006)],GOLD)
    for u in [-.217,-.096,.029,.149,.268,.389,.516]:
        pen(INK,.009,[(u,.339),(.153,.621)],.015)
    pen(INK,.028,[(-.253,.329),(.125,.302),(.557,.335)],.021)
    pen(SEAL,.021,[(.042,.451),(.262,.451)],.016)


def counter():
    g=Mesh()
    for x in (-.39,.39):
        for z in (-.183,.183):
            box(g,x,.396,z,.077,.802,.072,DARK)
            box(g,x,.119,z,.078,.083,.074,WOOD)
            box(g,x,.66,z,.081,.035,.076,GOLD)
        box(g,x,.226,0.,.056,.063,.394,WOOD)
    for z in (-.177,.177):
        box(g,0.,.744,z,.779,.092,.066,WOOD)
    box(g,0.,.213,0.,.84,.051,.4,DARK)
    for i,c in enumerate([BLUE,(122,63,48),TEA]):
        box(g,-.18,.261+.053*i,0.,.27,.051,.32,c)
        box(g,-.18,.261+.053*i,0.,.02,.056,.328,GOLD)
    box(g,0.,.809,0.,.981,.081,.547,DARK)
    box(g,0.,.854,0.,.961,.018,.519,WOOD)
    box(g,0.,.809,0.,.988,.013,.551,GOLD)
    for x in (-.424,.424):
        box(g,x,.872,-.143,.074,.018,.099,INK)
        box(g,x,.888,-.143,.06,.017,.078,SEAL if x<0 else BLUE)
    for i,c in enumerate([WHITE,PAPER]):
        a=.10+i*.041
        line(g,(-.412,.887,a),(-.268,.887,a),.021,c)
        box(g,-.376,.889,a,.012,.046,.043,SEAL)
    return g


def deskbook():
    g=Mesh()
    box(g,0.,.009,0.,.672,.023,.405,BLUE)
    for i in [-1,1]:
        box(g,i*.16,.033,0.,.313,.034,.39,PAPER)
        box(g,i*.16,.052,0.,.312,.005,.394,WHITE)
        for z in (-.173,.161):
            line(g,(i*.015,.057,z),(i*.298,.057,z),.0025,SEAL)
    for i in range(6):
        z=-.159+.061*i
        line(g,(-.009,.055,z),(.009,.055,z),.004,DARK)
    # Eleven hand marks and one unmistakable fish. The twelve vermilion
    # stamps represent shares, never a new money or item grant.
    rng=Random(35873)
    for i in range(12):
        x=-.279+.046*(i%6)+.316*(i//6)
        box(g,x,.058,.132,.023,.002,.023,SEAL)
        box(g,x,.059,.132,.008,.003,.008,WHITE)
        if i<11:
            for j in range(3):
                z=.079-.056*j
                line(g,(x-.012,.058,z),(x+.009,.058,z+.005),.0024,INK)
                line(g,(x-.005,.058,z+.015),(x+.003,.058,z-.016),.0021,INK)
                a=rng.uniform(-.007,.007)
                line(g,(x+a,.058,z-.004),(x+.007,.058,z-.011),.0023,INK)
                if (i+j)%3:
                    line(g,(x-.007,.058,z+.011),(x+.007,.058,z+.01),.0016,BLUE)
    # Place the last share's mark below the eleven short, anonymous columns.
    mark(g,.236,.057,-.054,.096)
    return g


def slip():
    g=Mesh()
    box(g,0.,.0,0.,.323,.006,.19,WHITE)
    for x in [-.151,.151]:
        line(g,(x,.006,-.086),(x,.006,.086),.0027,SEAL)
    mark(g,.0,.006,.008,.107)
    return g


GLYPHS={
    "T": ["06 46","26 20"], "O":["10 01 05 16 36 45 41 30 10"],
    "M":["00 06 23 46 40"], "E":["46 06 00 40","03 33"],
    "K":["00 06","46 02","13 40"], "I":["06 46","26 20","00 40"],
    "C":["45 36 16 05 01 10 30 41"], "H":["00 06","40 46","03 43"]}


def name(part):
    # The brush and the family slip use the same name lettered in three strokes.
    g=Mesh()
    for i,ch in enumerate("TOMEKICHI"):
        if i//3 != part:
            continue
        for path in GLYPHS[ch]:
            def xy(s):
                a,b=map(int,s)
                return (-.119+.027*i+.00415*a,.001,.0043*b-.0128)
            points=list(map(xy,path.split()))
            for a,b in zip(points,points[1:]):
                line(g,a,b,.00215,INK)
    return g


def hull():
    g=Mesh()
    # White folded stock, blue bottom seam and an upright central fold.
    for s in (-1,1):
        top=[(-.376,.254,s*.10),(.376,.254,s*.10),(.184,.0,s*.10),(-.184,.0,s*.10)]
        plane(g,top,WHITE if s<0 else PAPER)
        line(g,(-.192,.019,s*.103),(.192,.019,s*.103),.008,BLUE)
        plane(g,[(-.173,.056,0.),(.153,.056,0.),(.015,.367,s*.014)],PAPER if s<0 else TEA)
    for s in (-1,1):
        plane(g,[(s*.376,.254,-.10),(s*.376,.254,.10),(s*.184,0.,.10),(s*.184,0.,-.10)],TEA)
        line(g,(s*.376,.254,-.10),(s*.376,.254,.10),.008,BLUE)
    mark(g,0.,.12,-.104,.191,True)
    return g


def flap():
    g=Mesh()
    plane(g,[(-.365,0.,0.),(.365,0.,0.),(.303,-.091,0.),(-.303,-.091,0.)],PAPER)
    line(g,(-.304,-.089,0.),(.304,-.089,0.),.0045,TEA)
    for x in (-.278,.264):
        line(g,(x,-.063,-.002),(x+.007,-.035,-.002),.004,SEAL)
    return g


def tools():
    g=Mesh()
    for i in range(5):
        box(g,0.,.089+.173*i,0.,.734,.167,.436,WOOD if i%2 else (145,81,47))
    for x in (-.291,.291):
        box(g,x,.419,0.,.052,.83,.451,DARK)
        for i in range(3):
            box(g,x,.212+.019*i,0.,.068,.016,.461,GOLD)
    box(g,0.,.845,0.,.788,.036,.475,(97,59,31))
    for i in range(3):
        line(g,(-.33,.89,.124+i*.028),(-.179,.89,.124+i*.028),.012,WHITE)
    return g


def step():
    g=Mesh()
    box(g,0.,.315,0.,.428,.602,.349,(103,104,119))
    box(g,0.,.072,0.,.51,.117,.436,(89,91,104))
    box(g,0.,.622,0.,.758,.073,.417,(159,153,149))
    for i in range(3):
        a=-.14+.041*i
        line(g,(.261,.674,a),(.285,.677,a),.018,WHITE)
    return g


def pasted():
    g=Mesh()
    box(g,0.,.0,0.,.281,.003,.047,(244,218,163))
    box(g,.136,.003,.0,.011,.004,.045,TEA)
    return g


def precise(g):
    # Native vertex positions quantize at 1/128 unit. Store tiny moving parts
    # at 32x and restore their dimensions in scene, including the pivot.
    for arrays in g.parts.values():
        for p in arrays[0]:
            p *= 32.
    return g


def signature():
    """Write at a fixed desk, then offer the tracing just above the book."""
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from quarry_motion import blend
    from motfile import load
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    import numpy as np
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for t in range(140):
        offer=t>=100
        w=smooth(t,101,136) if offer else smooth(t,0,27)-smooth(t,66,98)
        stroke=smooth(t,27,66)
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            pitch=-.11-.314*w if offer else -.316-.182*w
            tilt={"spine":pitch,"head":-.177-.36*pitch if offer else -.083*w}.get(n)
            if tilt:
                mat=(local_matrix(key)@parent)[:3,:3]
                basis=mat@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(basis/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                start=np.array([30.,68.,8.9*np.sign(shoulder[2])])
                goal=np.array([47.4-17.25*stroke,75.9,3.]) if n=="upperN" else np.array([24.,68.,12.*np.sign(shoulder[2])])
                if offer:
                    side=np.sign(shoulder[2])
                    start=np.array([10.,72.,9.*side])
                    goal=np.array([30.5,75.2,8.9*side])
                hands(b,named,shoulder,start+(goal-start)*w,goals)
            if n in goals:
                local=goals[n]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return motion_bytes(parts,rows)


def build(out):
    from hoshi_roofs import write
    write(out/"pay_sign.mot",signature())
    for prop in [counter,step,tools]:
        save(out,"pay_"+prop.__name__,prop())
    for prop in [deskbook,slip,hull,flap,pasted]:
        save(out,"pay_"+prop.__name__,precise(prop()))
    for i in range(3):
        save(out,"pay_part"+str(i),precise(name(i)))


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
