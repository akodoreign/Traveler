"""Lantern, bokken and the three footprints on the Kakita practice ground."""
from math import pi, cos, sin, sqrt
import numpy as np

from borders.mesh import Mesh
from court_frames import PROJECT, save
from drop_soup_motion import aim, local_matrix, matrix, quaternion, smooth, unit
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box, plane, precise
from quarry_motion import blend
from ushimo_motion import hands

WOOD=(141,76,37)
GRAIN=(209,145,79)
END=(72,34,22)
GOLD=(246,191,87)
DARK=(58,44,39)


def bokken():
    g=Mesh()
    for i in range(14):
        a=i/14
        b=(i+1)/14
        def edge(t,v):
            return (.155+.806*t,.024*t*t+(.022-.01*t**3)*v,0)
        for d in (-1.,1.):
            c=[(x,y,.014*d) for x,y,_ in (edge(a,-1),edge(a,1),edge(b,1),edge(b,-1))]
            plane(g,c,WOOD if i%3 else (147,78,38))
            line(g,(c[0][0],c[0][1]+.012,.014*d),(c[3][0],c[3][1]+.012,.014*d),.002,GRAIN)
            side=[edge(v,d) for v in [a,b]]
            plane(g,[(x,y,z) for (x,y,_),z in zip(side+side[::-1],[-.014,-.014,.014,.014])],
                  GRAIN if d>0 else WOOD)
    box(g,.958,.024,0,.013,.022,.029,GRAIN)
    for i in range(4):
        x=-.133+i*.075
        line(g,(x,0,0),(x+.076,0,0),.019,WOOD)
        line(g,(x,0,0),(x+.006,0,0),.020,END)
    line(g,(.128,0,0),(.154,0,0),.055,END)
    line(g,(.154,0,0),(.159,0,0),.051,GRAIN)
    return g


def light():
    g=Mesh()
    for size,y,c in [(.49,.031,DARK),(.42,.084,END),(.37,.105,GOLD),(.42,.751,WOOD),(.5,.781,DARK)]:
        box(g,0,y,0,size,.041,size,c)
    box(g,0,.434,0,.325,.601,.325,(255,229,146))
    for a in (-1,1):
        for b in (-1,1):
            box(g,a*.169,.425,b*.169,.037,.679,.037,END)
            roof=[(.273*a,.799,.273*b),(.273*a,.799,-.273*b),(.041*a,.901,-.041*b),(.041*a,.901,.041*b)]
            plane(g,roof,DARK)
            plane(g,[(z,y,x) for x,y,z in roof],DARK)
        for y in (.159,.199,.687,.705):
            box(g,0,y,.166*a,.339,.014,.008,END)
            box(g,.166*a,y,0,.008,.014,.339,END)
        # Three diagonal cuts, one for each footfall.
        for i in range(3):
            h=.315+i*.096
            line(g,(-.079,h,a*.17),(.076,h+.063,a*.17),.014,END)
            line(g,(a*.17,h,-.079),(a*.17,h+.063,.076),.014,END)
    box(g,0,.914,0,.085,.065,.085,GOLD)
    return g


def step_mark():
    g=Mesh()
    box(g,0,.006,0,.167,.009,.088,(153,104,57))
    box(g,-.016,.011,0,.035,.008,.091,(195,145,88))
    for s in (-1,1):line(g,(-.098,.011,.042*s),(.103,.011,.043*s),.006,(199,162,124))
    return g


def legs(named,b,hip,ankle,out):
    foot,shin=named["foot"+b["name"][-1]],named["shin"+b["name"][-1]]
    a=np.linalg.norm(shin["bind"][3,:3]-b["bind"][3,:3])
    c=np.linalg.norm(foot["bind"][3,:3]-shin["bind"][3,:3])
    axis=unit(ankle-hip)
    length=np.clip(np.linalg.norm(ankle-hip),abs(a-c)+.02,a+c-.02)
    flat=(a*a+length*length-c*c)/(2*length)
    guide=np.array([1.,0.,0.])
    angle=unit(guide-axis*(guide@axis))
    knee=hip+axis*flat+angle*sqrt(a*a-flat*flat)
    out[b["name"]]=aim(b,shin,hip,knee)
    out[shin["name"]]=aim(shin,foot,knee,hip+axis*length)
    out[foot["name"]]=foot["bind"]


def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    # First, second and third steps, then an intact guard. The timing hitch
    # in the opening is made in the event player rather than baked into gait.
    for i in range(300):
        kata=i<120
        foot=0. if not kata else min(i/32,3.)
        n=int(foot)
        t=smooth(foot-n,0.,1.)
        weight=-1 if n%2 else 1
        lift=(1.-cos(2*pi*t))*.5
        cut=smooth(i,37,77)-smooth(i,82,95) if kata else 0.
        settle=smooth(i,90,115) if kata else 0.
        sit=(1.-smooth(i,124,177)) if 120<=i<180 else 0.
        nod=(smooth(i,182,213)-smooth(i,213,247)) if 180<=i<250 else 0.
        startle=smooth(i,250,275) if i>=250 else 0.
        world,goals={},{}
        for j,b in enumerate(parts):
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            p=world.get(b["parent"],np.eye(4))
            if name in ("pelvis","sheathed"):
                key["p"][1]-=38.*sit+((4.8+1.4*lift+2.*settle) if kata else startle*3.)
            tilt={"spine":-.103*kata-.16*sit+.159*startle,
                  "head":-.071-.197*nod-.178*sit}.get(name)
            if tilt:
                mat=(local_matrix(key)@p)[:3,:3]
                rel=mat@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(rel/np.array(key["s"])[:,None])
            if name.startswith(("upper","thigh")):
                side=1. if name[-1]=="F" else -1.
                loc=(local_matrix(key)@p)[3,:3]
                if name.startswith("upper"):
                    if kata:
                        # Both hands hold one grip, lifting in unison and
                        # turning the edge through a shallow arc.
                        yaw=.524+.827*cut-.978*settle
                        center=np.array([20.-11.*cut,83.+30.*cut-6.*settle,0.])
                        goal=center-side*np.array([5.1*cos(yaw),5.1*sin(yaw),-1.8])
                    elif i<180:
                        yaw=.524-.59*sit
                        center=np.array([20.+4.*sit,83.-52.*sit,0.])
                        goal=center-side*np.array([5.1*cos(yaw),5.1*sin(yaw),-1.8])
                    elif i>=250:goal=np.array([21.-9.*startle,85.+7.*startle,side*(3.+22.*startle)])
                    else:goal=np.array([7.,61.,side*15.])
                    hands(b,named,loc,goal,goals)
                elif kata or sit>0.:
                    # F sits on screen left when the actor faces upstage.
                    x=9.6*side*weight*(2*t-1) if kata else -15.*sit
                    y=5.4+(8.1*lift if side==weight else 0.)
                    legs(named,b,loc,np.array([x,y,side*(7.+sit*2.)]),goals)
            if name in goals:
                key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


NAMES=("bokken","lamp","step")


def build(root):
    for name,g in zip(NAMES,(bokken(),light(),step_mark())):save(root,"academy_"+name,precise(g))
    write(root/"academy_footwork.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
