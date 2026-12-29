"""Narrow shelf trolley, gold-edged lacquer box and loose pages."""
from math import pi, cos, sin
from random import Random

from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import disk, line
from payroll_props import box, precise, plane

RED=(132,27,21)
WAX=(226,54,24)
BROWN=(103,50,23)
DARK=(42,25,24)
INK=(23,27,43)
GOLD=(232,167,71)
PAPER=(247,219,148)
ROLLED=(255,236,183)
INDIGO=(18,53,90)


def scroll(g,x,y,z,width,depth):
    box(g,x,y,z,width,.007,depth,PAPER)
    for k in (-1,1):
        length=width*.56
        u=z+k*depth*.5
        line(g,(x-length,y+.016,u),(x+length,y+.016,u),.013,BROWN)
        line(g,(x-width*.5,y+.016,u),(x+width*.5,y+.016,u),.025,ROLLED)
        for side in (-1,1):
            v=x+width*.47*side
            line(g,(v-.005,y+.016,u),(v+.005,y+.016,u),.026,INDIGO)
    rng=Random(113)
    for ix in range(7):
        for j in range(rng.randrange(4,9)):
            u=x+width*(3-ix)*.108
            v=z+depth*(j-3.5)*.085
            line(g,(u-.007,y+.006,v),(u+.006,y+.006,v+.009),.0026,INK)
            line(g,(u+.004,y+.006,v-.004),(u-.002,y+.006,v+.010),.0022,INK)
    disk(g,x-.32*width,y+.008,z-.31*depth,.011,.013,RED)


def desk(g,w,d,h):
    for sx in (-1,1):
        x=sx*(w*.5-.06)
        for sz in (-1,1):
            z=sz*(d*.5-.068)
            box(g,x,h*.5,z,.049,h,.049,DARK)
            box(g,x,.07,z,.053,.032,.053,BROWN)
            box(g,x,h-.14,z,.055,.014,.055,GOLD)
        box(g,x,.186,0,.027,.034,d-.12,DARK)
    box(g,0,h-.085,0,w-.1,.074,d-.09,BROWN)
    box(g,0,h-.04,0,w,.048,d,DARK)
    box(g,0,h-.028,0,w+.001,.005,d+.001,GOLD)
    for i in range(4):
        box(g,0,h-.008,d*(i-1.5)*.25,w-.018,.016,d*.25,(119+8*(i%3),68,37))


def cupboard():
    g=Mesh()
    desk(g,.684,.637,.74)
    box(g,0,.467,0,.544,.031,.536,DARK)
    for i in range(4):
        line(g,(-.174,.523,.123-i*.085),(.189,.523,.123-i*.085),.039,PAPER)
    box(g,0,.791,0,.515,.088,.373,RED)
    box(g,0,.755,0,.534,.02,.391,DARK)
    box(g,0,.825,0,.527,.008,.385,GOLD)
    box(g,0,.838,0,.523,.021,.38,RED)
    for side in (-1,1):
        box(g,side*.246,.81,0,.043,.098,.382,BROWN)
    box(g,0,.849,0,.476,.013,.348,INK)
    return g


def lid():
    g=Mesh()
    box(g,0,.008,0,.552,.048,.395,RED)
    box(g,0,.016,0,.555,.01,.397,GOLD)
    box(g,0,.033,0,.523,.01,.366,DARK)
    box(g,0,.039,0,.506,.004,.349,RED)
    for i in range(3):
        x=(i-1)*.15
        for j in range(8):
            a,b=j*pi/4,(j+1)*pi/4
            line(g,(x+.052*cos(a),.045,.045*sin(a)),(x+.052*cos(b),.045,.045*sin(b)),.003,GOLD)
            line(g,(x+.025*cos(a),.045,.023*sin(a)),(x,.045,0),.002,GOLD)
    return g


def seal():
    g=Mesh()
    for i in range(6):
        disk(g,0,.049+i*.003,0,.063-.001*i,.056-.001*i,WAX if i==5 else RED,.105)
    disk(g,0,.068,0,.039,.035,(170,33,18))
    for j in range(13):
        a=j*2*pi/13
        line(g,(.009*cos(a),.071,.009*sin(a)),(.030*cos(a),.071,.027*sin(a)),.0032,GOLD)
    box(g,0,.044,0,.034,.007,.393,PAPER)
    return g


def play():
    g=Mesh()
    scroll(g,0,0,0,.348,.26)
    return g


def leaf():
    g=Mesh()
    for i in range(4):
        def p(u,v):
            return (u,.024*cos(v*19),v)
        u,v=i*.07-.14,(i+1)*.07-.14
        plane(g,[p(-.102,u),p(.102,u),p(.102,v),p(-.102,v)],PAPER if i%2 else ROLLED)
    return g


def unseal():
    """Follow the leading edge of the lid, then grip the rod and tip the script up."""
    import numpy as np
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from quarry_motion import blend
    from motfile import load
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for t in range(211):
        reach=smooth(t,1,22)
        angle=1.47*(.5-.5*cos(pi*min(1.,max(0.,(t-24.)/52.))))
        release=smooth(t,41,52)
        lower=smooth(t,53,88)
        read=smooth(t,106,168)
        see=smooth(t,145,182)
        bend=-.07-.37*reach-.19*lower+.45*read
        # The lid runs free as it passes the first third of its travel.
        arc=min(angle,.518)
        x=12.+23.*reach+35.*(1.-cos(arc))-6.*release+13.*lower-17.*read
        y=67.+10.2*reach+35.*sin(arc)-7.*release-9.8*lower+10.*read
        handspan=14.-5.5*reach+4.7*release+1.3*lower
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            src=b["keys"][2186]
            key=blend(src,src,0.)
            tilt={"spine":bend,"head":-.17-.08*see}.get(n)
            if tilt:
                mat=(local_matrix(key)@parent)[:3,:3]
                desired=mat@matrix(np.array([0.,0.,1.]),tilt)
                relative=desired@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(relative/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                hands(b,named,shoulder,np.array([x,y,np.sign(shoulder[2])*handspan]),goals)
            if n in goals:
                key["q"]=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return motion_bytes(parts,rows)


def build(root):
    from hoshi_roofs import write
    write(root/"ninth_lift.mot",unseal())
    for key,fn in (("cupboard",cupboard),("lid",lid),
                   ("seal",seal),("play",play),("leaf",leaf)):
        save(root,"ninth_"+key,precise(fn()))


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
