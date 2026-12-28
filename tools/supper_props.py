"""Serving boards, wrapped parcels and a shared toasted cake. M430 only."""
from math import cos, pi, sin
from random import Random

from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import disk, line
from payroll_props import box, plane, precise

DARK = (60,33,24)
RED = (143,42,24)
CEDAR = (175,97,42)
HONEY = (226,153,72)
GOLD = (239,186,62)
LEAF = (62,101,46)
RICE = (255,239,200)
INDIGO = (29,53,96)
TEAL = (24,117,113)


def table(seat=False):
    g = Mesh()
    width, height = (.416, .19) if seat else (.76, .753)
    for s in (-1, 1):
        for t in (-1, 1):
            x, z = s*(width/2-.068), t*.157
            box(g, x, height/2, z, .067, height, .067, DARK)
            box(g, x, .049, z, .078, .076, .078, CEDAR)
        box(g, 0, height*.56, s*.157, width-.097, .052, .038, CEDAR)
    box(g, 0, height-.041, 0, width-.05, .075, .41, RED)
    box(g, 0, height-.011, 0, width, .044, .48, CEDAR)
    if seat:
        box(g, 0, height+.052, 0, .448, .083, .46, INDIGO)
        box(g, 0, height+.09, 0, .42, .023, .43, TEAL)
    else:
        for j in range(6):
            box(g, 0, height+.013, (j-2.5)*.078, width-.009, .016, .077,
                HONEY if j in (1,4) else (206,132,59))
    return g


def tray():
    g = Mesh()
    box(g, 0, 0, 0, .452, .033, .318, DARK)
    box(g, 0, .017, 0, .447, .014, .316, RED)
    for s in (-1, 1):
        box(g, 0, .03, s*.149, .462, .033, .021, DARK)
        box(g, s*.217, .03, 0, .023, .033, .284, DARK)
        box(g, 0, .044, s*.149, .454, .01, .022, GOLD)
        box(g, s*.236, .017, 0, .04, .039, .139, CEDAR)
        pts=[(-s*.162,.025,-.081),(s*.013,.027,-.075),(s*.183,.026,.069),(s*.114,.026,.082)]
        plane(g,pts,LEAF)
        line(g,pts[0],pts[2],.003,(175,181,73))
    return g


def packet():
    g=Mesh()
    box(g,0,.056,0,.32,.112,.213,TEAL)
    box(g,0,.101,0,.29,.056,.196,(38,139,125))
    for s in (-1,1):
        plane(g,[(s*.16,.114,-.092),(s*.16,.114,.092),(.0,.146,.0)],(64,169,143))
        box(g,s*.103,.131,0,.017,.003,.182,INDIGO)
        box(g,s*.103,.059,-.108,.017,.104,.006,INDIGO)
        for j in (-1,0,1):disk(g,s*.068,.134,j*.06,.013,.013,(242,205,103))
        box(g,.0,.062,s*.109,.021,.117,.006,HONEY)
    box(g,0,.135,0,.024,.019,.196,GOLD)
    line(g,(-.16,.144,.0),(.16,.144,.0),.006,GOLD)
    return g


def knot():
    g=Mesh()
    for s in (-1,1):
        a=(0,0,0)
        for j in range(1,17):
            t=j*pi/8
            v=(s*.043*(1-cos(t)),.017*(1-cos(t))+.009*sin(t),.024*sin(t))
            line(g,a,v,.0066,(255,202,63))
            a=v
        line(g,a,(.077*s,.002,-.072),.007,(255,193,44))
    box(g,0,.01,0,.027,.022,.025,(237,126,22))
    return g


def cake(side, raw=False):
    """Two complementary halves with a torn rice seam and a toasted surface."""
    g=Mesh()
    cols=[(219,179,122),RICE,(255,236,197),RICE] if raw else [
        (153,81,26),(235,177,94), (210,124,50) if side>0 else (249,203,129),
        (159,74,23) if side>0 else (234,171,92)]
    rings=[]
    for y,r in [(-.026,.83),(-.019,1.),(.012,1.02),(.03,.87),(.04,.51)]:
        ring=[]
        for j in range(19):
            t=pi*j/18
            w=r*(1+.022*sin(3*t+.8)+.02*cos(7*t))
            ring.append((side*(.12*w*sin(t)-.052),y+.002*sin(t*5),.089*w*cos(t)))
        if rings:
            a=rings[-1]
            for j in range(18):
                plane(g,[a[j],a[j+1],ring[j+1],ring[j]],cols[len(rings)-1])
            plane(g,[a[0],a[-1],ring[-1],ring[0]],RICE)
        rings.append(ring)
    for a,c in [(rings[-1],cols[-1]),(rings[0],cols[0])]:
        for i in range(1,len(a)-1):plane(g,[a[0],a[i],a[i+1]],c)
    rng=Random(13+side)
    for i in range(22):
        theta,u=rng.uniform(.2,2.93),rng.uniform(.11,.46)
        x,z=side*(.12*u*sin(theta)-.052),.089*u*cos(theta)
        disk(g,x,.042,z,.0046,.0038,
             (244,214,157) if raw else (249,157,59) if side>0 and i%4==0 else (112,52,16))
    for i in range(8):
        line(g,(-.054*side,-.012,(i-4)*.015),
            (-.055*side,.019,(i-3.75)*.015),.006,(255,237,194))
    return g


def coals():
    g=Mesh()
    iron=(54,45,46)
    for r,y,h,c in [(.288,.0,.087,DARK),(.251,.078,.46,RED),(.274,.48,.037,HONEY),
                    (.304,.502,.096,iron),(.264,.595,.019,(87,27,20))]:
        g.tube("ink",(0,y,0),(0,y+h,0),r,20,col=c)
    for j in range(14):
        t=j*pi/7
        a,b=.241*cos(t),.241*sin(t)
        line(g,(a,.095,b),(a,.46,b),.012,CEDAR)
        box(g,.181*cos(t),.625,.181*sin(t),.074,.047,.069,(218,69+9*(j%5),25))
        box(g,.115*cos(t),.649,.115*sin(t),.059,.05,.061,(67,42,37))
    for s in (-1,1):
        line(g,(s*.26,.588,0),(s*.26,.754,0),.023,iron)
    for h,r,c in [(.749,.324,iron),(.777,.318,(82,64,52)),(.784,.292,(51,43,43))]:
        g.tube("ink",(0,h-.011,0),(0,h+.011,0),r,28,col=c)
    line(g,(.297,.743,0),(.56,.792,0),.036,DARK)
    return g


def sleeve(cloth):
    """Lined cloth behind each sleeve seam during the deep bend at the bite."""
    mesh=Mesh()
    rng=Random(1084)
    previous=[]
    for i in range(10):
        theta=(i/9.-.5)*pi
        ring=[]
        for j in range(16):
            h=j*pi/8
            r=.063*cos(theta)*(1.+.048*sin(6.*h))
            ring.append((r*cos(h),.069*sin(theta),r*sin(h)))
        if previous:
            for j in range(16):
                k=(j+1)%16
                v=rng.uniform(.83,1.1)*(.76 if i==8 else 1.)
                plane(mesh,[previous[j],previous[k],ring[k],ring[j]],tuple(int(c*v) for c in cloth))
        previous=ring
    return mesh


def hearth():
    """Stone ring and kindling only. The Lion road fire also carries a letter."""
    from lion_road_art import wedge
    g,r=Mesh(),Random(205)
    for i in range(10):
        h=i*pi/5
        wedge(g,r,.473*cos(h),-.01,.473*sin(h),.168,r.uniform(.145,.228),.14,(104,105,96))
        g.tube("ink",(.41*cos(h),.081,.39*sin(h)),(-.09*cos(h),.28,-.09*sin(h)),.069,6,col=DARK)
    return g


def steam():
    g=Mesh()
    a=(0,0,0)
    for i in range(1,15):
        b=(.021*sin(.476*i),.015*i,.016*cos(.54*i))
        line(g,a,b,.0046-i*.00026,(235,219,195))
        a=b
    return g


def supper_motion():
    """Give, break, offer and eat, using the same seated base as the noodle stall."""
    import numpy as np
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from quarry_motion import blend
    from motfile import load
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    parts=load(PROJECT/"resource/native_environment/taneo_chair.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for t in range(246):
        # Hands take the cake, pull it apart, reach across, and lift their portions.
        take=smooth(t,0,31)
        tear=smooth(t,38,61)
        offer=smooth(t,68,97)-smooth(t,109,144)
        regroup=smooth(t,109,144)
        mouth=smooth(t,151,178)-smooth(t,194,215)
        ease=smooth(t,215,244)
        pitch=-.17*take-.12*offer+.19*mouth+.13*ease
        nod=-.18*smooth(t,175,183)+.147*smooth(t,185,193)-.08*smooth(t,213,226)+.08*smooth(t,226,244)
        world,goals={},{}
        for i,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            q=b["keys"][0]
            key=blend(q,q,0.)
            tilt={"spine":pitch,"head":nod-pitch*.32}.get(name)
            if tilt:
                rt=(local_matrix(key)@parent)[:3,:3]
                basis=rt@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(basis/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                side=np.sign(shoulder[2])
                rest=np.array([16.,46.,9.*side])
                goal=np.array([27.-6.*tear,55.+4.*tear,(5.6+6.*tear)*side])
                if name=="upperN":
                    goal+=offer*np.array([13.,-.6,8.])
                goal+=regroup*(np.array([19.4,57.,5.*side])-goal)
                goal+=mouth*(np.array([12.15,74.6,5.2*side])-goal)
                target=rest+(goal-rest)*take*(1.-ease)
                hands(b,named,shoulder,target,goals)
            if name in goals:
                local=goals[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return motion_bytes(parts,rows)


def carrying():
    """Reach to the knot, set the covered tray down, then tend the pan."""
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from motfile import load
    from quarry_motion import blend
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    import numpy as np
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for t in range(175):
        check=t<62
        tie=smooth(t,0,21)-smooth(t,44,61)
        pull=smooth(t,23,38)
        lower=smooth(t,63,108)
        lift=smooth(t,111,161)
        bend=-.29-.37*tie if check else -.20-.64*lower if t<110 else -.45+.066*lift
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2186],0.)
            tilt={"spine":bend,"head":-.1-.27*bend}.get(n)
            if tilt:
                mat=(local_matrix(key)@parent)[:3,:3]
                basis=mat@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(basis/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                side=np.sign(shoulder[2])
                if check:
                    target=[20.+14.8*tie,68.-.7*tie,side*(12.-8.9*tie)+(-3.+5.*pull)*tie]
                elif t<110:
                    target=[23.5+15.*lower,71.-25.*lower,side*10.5]
                else:
                    target=[35.-8.*lift,57.+14.*lift,side*10.3]
                hands(b,named,shoulder,np.array(target),goals)
            if n in goals:
                local=goals[n]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return motion_bytes(parts,rows)


def build(root):
    from hoshi_roofs import write
    for k,g in (("table",table()),("seat",table(True)),("tray",tray()),("parcel",packet()),
                ("knot",knot()),("coals",coals()),("hearth",hearth()),("steam",steam()),("toast",cake(1)),
                ("red",sleeve((84,17,20))),("ochre",sleeve((117,64,15))),
                ("gold",cake(-1)),("pale",cake(1,True)),("white",cake(-1,True))):
        save(root,"supper_"+k,precise(g))
    write(root/"supper_share.mot",supper_motion())
    write(root/"supper_hold.mot",carrying())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
