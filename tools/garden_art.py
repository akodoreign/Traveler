"""Tadaka raises a lacquer cup. A torn sleeve, one stroke and three steps."""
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

GOLD = (234, 172, 69)
INK = (28, 28, 41)
CLARET = (131, 34, 24)
PEARL = (235, 241, 249)
BLUE = (105, 169, 212)
TEAL = (48, 89, 122)
WOOD = (122, 66, 39)


def toast():
    g=Mesh()
    rings=[(.024,.0),(.024,.012),(.032,.015),(.053,.044),(.056,.055),
           (.058,.058),(.054,.061),(.050,.057),(.042,.041),(.002,.041)]
    for i,color in enumerate([INK,GOLD,CLARET,CLARET,GOLD,GOLD,CLARET,INK,(230,177,103)]):
        def dot(j,k):
            r,h=rings[k]
            return (r*cos(j*pi/10),h,r*sin(j*pi/10))
        for j in range(20):
            plane(g,[dot(j,i),dot(j+1,i),dot(j+1,i+1),dot(j,i+1)],color)
    return g


def sword():
    g=Mesh()
    for i in range(26):
        a=i/26
        b=(i+1)/26
        def blade(u,h,d):
            return (.115+.703*u,.040*u*u+h*(.018 if u<1 else .002),.004*d)
        for side in (-1,1):
            plane(g,[blade(a,1,side),blade(b,1,side),blade(b,-1,side),blade(a,-1,side)],(155,179,202))
            line(g,blade(a,-1,side),blade(b,-1,side),.003,PEARL)
            line(g,blade(a,1,side),blade(b,1,side),.002,TEAL)
    line(g,(-.117,0,0),(.106,0,0),.018,INK)
    for i in range(9):
        x=i*.024-.117
        line(g,(x,0,0),(x+.004,0,0),.0188,TEAL if i else GOLD)
    line(g,(.1,0,0),(.112,0,0),.055,GOLD)
    line(g,(.112,0,0),(.117,0,0),.050,INK)
    return g


def torn():
    g=Mesh()
    for j in range(14):
        def strip(i,h):
            t=i/14
            edge=.294+.037*sin(4*i)+.021*cos(i)
            return (.032+.026*sin(t*14.)+.047*h,-edge*h,(t-.5)*(.061+.194*h))
        a,b,c,d=strip(j,0),strip(j,1),strip(j+1,1),strip(j+1,0)
        for v,w,color in [(0.,.122,BLUE),(.122,.153,GOLD),(.153,.89,PEARL),(.89,1.,BLUE)]:
            plane(g,[strip(j,v),strip(j,w),strip(j+1,w),strip(j+1,v)],color)
        line(g,b,(b[0]+.005,b[1]-.031,b[2]),.002,PEARL)
        if j%4==0:
            line(g,strip(j,.22),strip(j,.74),.002,TEAL)
    return g


def screen():
    g=Mesh()
    for i in range(3):
        z=(i-1)*.528
        x=abs(i-1)*.116
        box(g,x,.85,z,.02,1.55,.518,(239,212,150))
        for k in (-1,1):
            box(g,x,.82,z+k*.256,.053,1.64,.027,INK)
            box(g,x, .85+k*.759,z,.04,.032,.52,WOOD)
            box(g,x+.014,.82,z+k*.21,.003,1.43,.005,GOLD)
            box(g,x,.053,z,.23,.044,.18,WOOD)
        for j in range(9):
            y=.25+.09*j+.08*sin(5*j+i)
            z0=z+.136*sin(4*i+j*.7)
            line(g,(x+.018,y,z0),(x+.018,y+.153,z+.179*sin(4*i+j*.8)),.004,TEAL)
            for n in (-1,1):
                line(g,(x+.022,y,z0),(x+.022,y+.083,z0+n*.063),.007,(57,100,88))
    return g


ART={"cup":toast,"edge":sword,"silk":torn,"leaves":screen}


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
    """Cup, torn sleeve, stroke, collapse, three short steps and the warning."""
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for i in range(393):
        # Restrict each segment to its own interval for sampling on held lines.
        cup=smooth(i,0,57) if i<60 else 0.
        cry=smooth(i,60,117) if 60<=i<120 else 0.
        attack=120<=i<210
        lift=smooth(i,120,152) if attack else 0.
        swing=smooth(i,152,171) if attack else 0.
        fall=smooth(i,210,267) if 210<=i<270 else 0.
        walk=270<=i<366
        warning=smooth(i,366,391) if i>=366 else 0.
        stride=min(3.,(i-270.)/31.) if walk else 0.
        parity=1 if int(stride)%2==0 else -1
        w=smooth(stride-int(stride),0.,1.)
        rise=.5-.5*cos(w*pi*2.)
        lean=.036+.302*cry+.08*swing+.076*walk+.147*warning
        recoil=.122*fall
        world,goals={},{}
        for j,b in enumerate(parts):
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2186],0.)
            name=b["name"]
            if name in ("pelvis","sheathed"):
                key["p"][1]-=3.1*swing+rise*1.8+4.*fall
            tilt={"spine":recoil-lean,"head":-.026-.105*cup-.307*cry-.07*warning}.get(name)
            if tilt:
                m=(local_matrix(key)@parent)[:3,:3]
                r=m@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(r/np.array(key["s"])[:,None])
            if name.startswith(("upper","thigh")):
                side=1 if name[-1]=="F" else -1
                hip=(local_matrix(key)@parent)[3,:3]
                if name.startswith("upper"):
                    goal=[8.,56.,side*14.]
                    if cup:
                        if side>0: goal=[8.+21.*cup,56.+42.*cup,14.-10.*cup]
                        else: goal=[8.+10.*cup,56.+9.*cup,-14.+8.*cup]
                    elif cry:
                        goal=[8.+15.*cry,56.+(27.+side*5.)*cry,side*(14.-9.*cry)]
                    elif attack:
                        angle=.211+1.04*lift-1.90*swing
                        x=18.-9.*lift+17.*swing
                        y=71.+39.*lift-45.*swing
                        goal=[x-5.3*side*cos(angle),y-5.3*side*sin(angle),side*1.28]
                    elif fall:
                        goal=[8.+11.*fall,56.+23.*fall,side*(14.+20.*fall)]
                    elif walk:
                        goal=[11.+8.*side*parity*(1.-2.*w),58.,side*15.]
                    elif warning and side>0:
                        goal=[8.+20.*warning,56.+22.*warning,14.-11.*warning]
                    hands(b,named,hip,np.array(goal),goals)
                elif walk or attack or fall:
                    x=side*(9.6*parity*(2.*w-1.) if walk else 12.*swing-6.*fall)
                    ankle=np.array([x,5.4+(8.*rise if side==parity else 0.),side*7.])
                    legs(named,b,hip,ankle,goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[j].append(key)
    return motion_bytes(parts,rows)


def build(root):
    for name,source in ART.items():
        save(root,"banquet_"+name,precise(source()))
    write(root/"banquet_visit.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
