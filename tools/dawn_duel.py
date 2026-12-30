"""The left foot, first blood and the manuscript on the white sand."""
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



INK=(36,46,70)
WHITE=(250,247,234)
GOLD=(209,163,80)
SILVER=(181,202,216)
BLUE=(83,128,167)
RED=(170,38,42)


def steel(son):
    g=Mesh()
    edge=(45,91,131) if son else (48,43,56)
    line(g,(-.122,0.,0.),(.102,0.,0.),.012,WHITE)
    for i in range(15):
        x=-.117+.014*i
        for side in (-1.,1.):
            line(g,(x,-.012,.006*side),(x+.016,.012,.006*side),.004,edge)
    line(g,(-.129,0.,0.),(-.119,0.,0.),.015,GOLD)
    line(g,(.091,0.,0.),(.101,0.,0.),.038,INK)
    line(g,(.102,0.,0.),(.107,0.,0.),.034,GOLD)
    line(g,(.106,0.,0.),(.124,0.,0.),.016,GOLD)
    for i in range(24):
        def p(t,y=0.,z=0.):
            return (.12+.647*t,.024*t*t+y,z)
        a,b=i/24.,(i+1)/24.
        w=.014-.003*a**4
        for side in (-1,1):
            plane(g,[p(a,w,.003*side),p(b,w,.003*side),p(b,-.003,.004*side),p(a,-.003,.004*side)],SILVER)
            plane(g,[p(a,-.003,.004*side),p(b,-.003,.004*side),p(b,-w),p(a,-w)],(252,254,251))
        plane(g,[p(a,w,.003),p(b,w,.003),p(b,w,-.003),p(a,w,-.003)],INK)
    for d in (-1.,1.):
        plane(g,[p(1.,w,.003*d),p(1.,-w,0.),p(1.048,w)],WHITE)
    return g


def saya():
    g=Mesh()
    for i in range(16):
        t=i/16.
        nxt=t+.0625
        a=(.108+.703*t,.026*t*t,.0)
        b=(.108+.703*nxt,.026*nxt*nxt,.0)
        line(g,a,b,.023,INK)
        if i in (0,1,14):line(g,a,(a[0]+.006,a[1],0.),.024,GOLD)
    return g


def manuscript():
    g=Mesh()
    box(g,0.,0.,0.,.185,.018,.125,WHITE)
    for y in (-.009,.009):box(g,0.,y,0.,.189,.003,.127,BLUE)
    box(g,.033,.012,0.,.037,.002,.089,WHITE)
    for j in range(4):box(g,.036,.014,.028-.017*j,.016,.001,.008,INK)
    for x in (-.063,-.058):
        box(g,x,.0,0.,.005,.022,.129,GOLD)
    box(g,.014,.016,.028,.015,.003,.017,RED)
    return g


def mark():
    g=Mesh()
    for i in range(9):
        t=i/9
        line(g,(-.056+.115*t,.002*sin(i),.013*t),(-.056+.115*(t+.113),.002*sin(i+1),.013*(t+.113)),
             .0018+.0016*sin(pi*t),RED)
    return g


def prints():
    g=Mesh()
    for i in range(9):
        y=-.045+.01*i
        box(g,.013*sin(i*.85),.001,y,.139+.018*cos(i),.002,.009,(193,164,117))
    for i in range(13):
        x=(i-6)*.014
        box(g,x,.003,.036+.009*sin(i),.009,.005,.011,(235,217,178))
    return g


def position(i,side):
    foot=min(i/32,3.)
    n=min(int(foot),2)
    t=smooth(foot-n,0.,1.)
    weight=1. if n%2==0 else -1.
    lift=sin(pi*t)**2 if weight==side else 0.
    x=9.6*side*weight*(2*t-1)
    return (x,5.4+6.1*lift,side*7.8),lift


def grip_axes(i):
    # Local +Z runs across the closed palm towards the index finger.
    if i<132:
        angle=-1.039+1.52*smooth(i,98,126)
    elif i<192:
        angle=.06+.095*smooth(i,132,161)
    elif i<245:
        angle=.155-1.185*smooth(i,192,239)
    elif i<340:
        angle=-1.013
    elif i<400:
        angle=-1.013-1.951*smooth(i,340,361)
    else:
        angle=-1.01
    c,s=cos(angle),sin(angle)
    # Turn the wrists with the hilt. During sheathing the blade tip points
    # aft, so the thumb rests against the guard with the palm facing in.
    axis=np.array([c,s,0.])
    normal=np.array([-s,c,0.])
    # Both hand parents have a reflected global bind. Correct the basis
    # before extracting rotation in the parent's local coordinates.
    return np.array([np.cross(axis,normal),normal,axis])


def closing(i,side):
    return i<245 or 245<=i<400 and (side<0 or i>=361)


def goals(i,side):
    # +X is the direction of the opponent. Use the actual hand line for the sword.
    def guard(front=21.,height=76.,angle=-.86):
        return np.array([front-4.9*side*cos(angle),height-4.9*side*sin(angle),0.])
    if i<132:
        rise=smooth(i,98,126)
        return guard(18.+6.*rise,76.+9.*rise,-1.039+1.52*rise)
    if i<192:
        steady=smooth(i,132,161)
        return guard(22.+2.8*steady,87.+5.*steady,.06+.095*steady)
    if i<245:
        drop=smooth(i,192,239)
        return guard(24.8-5.*drop,92.-14.*drop,.155-1.185*drop)
    if i<340:
        examine=smooth(i,245,298)
        # Inspect the sword-side sleeve without turning the other hand into the blade.
        if side<0:return np.array([22.-3.*examine,77.-5.*examine,-8.-4.*examine])
        return np.array([22.+4.*examine,78.+10.*examine,9.+6.*examine])
    if i<400:
        turn=smooth(i,340,361)
        take=smooth(i,361,398)
        if side>0:
            return np.array([26.-33.*turn+12.*take,88.-17.*turn+2.*take,15.+2.5*turn])
        return np.array([19.+6.*turn-9.*take,72.+5.*turn-2.*take,-12.+29.5*smooth(i,340,358)])
    if i<476:
        give=smooth(i,400,446)
        return np.array([13.+21.*give,62.+13.*give,side*(15.-8.*give)])
    if i<534:
        receive=smooth(i,477,521)
        return np.array([34.-14.*receive,75.+4.*receive,side*7.])
    return guard(19.,77.,-.86)


def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for i in range(550):
        step=min(96,i)
        lean=.068+.044*smooth(i,94,127)if i<132 else .031
        watch=.041
        if 245<=i<340:
            lean=.031+.061*smooth(i,245,305)
            watch=.041+.361*smooth(i,245,305)
        if 340<=i<400:
            lean=.092
            watch=.402-.224*smooth(i,340,399)
        if 400<=i<476:
            lean=.031+.126*smooth(i,400,446)
            watch=.047+.109*smooth(i,400,446)
        if 476<=i<534:
            lean=.157-.126*smooth(i,477,521)
            watch=.156
        world={}
        target={}
        for j,b in enumerate(parts):
            name=b["name"]
            key=blend(b["keys"][2186],b["keys"][2186],0.)
            p=world.get(b["parent"],np.eye(4))
            if name in ("pelvis","sheathed"):key["p"][1]-=5.3
            tilt={"spine":-lean,"head":-watch}.get(name)
            if tilt:
                k=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(p[:3,:3])
                if name=="spine" and 340<=i<400:
                    # Turn his shoulders towards the left hip as the blade goes home.
                    k=k@p[:3,:3]@matrix(np.array([0.,1.,0.]),-.764*smooth(i,340,357))@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(k/np.array(key["s"])[:,None])
            if name.startswith(("upper","thigh")):
                side=1. if name[-1]=="F"else -1.
                loc=(local_matrix(key)@p)[3,:3]
                if name.startswith("upper"):
                    spot=goals(i,side)
                    if closing(i,side):
                        spot-=np.array([side*1.39,4.04,0.])@grip_axes(i)
                    hands(b,named,loc,spot,target)
                else:
                    ankle,_=position(step,side)
                    legs(named,b,loc,np.array(ankle),target)
            if name in target:
                key["q"]=quaternion((target[name]@np.linalg.inv(p))[:3,:3])
            if name.startswith("hand") and closing(i,1 if name[-1]=="F"else -1):
                key["q"]=quaternion(grip_axes(i)@np.linalg.inv(p[:3,:3]))
            if name.startswith(("thumb","index","middle","ring","little")) and closing(i,1 if "F" in name else -1):
                # Reuse each hand's existing curved finger chain around the grip.
                key=blend(b["keys"][55 if "F" in name else 68],b["keys"][2186],0.)
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


FORMS={"son":lambda:steel(True),"father":lambda:steel(False),"ink":manuscript,"line":mark,"sand":prints,"saya":saya}


def build(root):
    for tag,fn in FORMS.items():
        save(root,"duel_"+tag,precise(fn()))
    write(root/"duel_dawn.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
