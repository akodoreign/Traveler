"""Props for the guest mat, the yard, Morishu's cell and the roadside farewell."""
from math import cos, sin, pi

import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box, precise
from quarry_motion import blend
from ushimo_motion import hands

INDIGO=(38,56,88)
BLACK=(41,35,33)
MULBERRY=(135,46,37)
STEEL=(191,202,208)
WHITE=(241,234,212)
BAMBOO=(191,147,93)
HONEY=(226,176,83)
BLUE=(32,100,110)
GREEN=(119,96,47)


def cup(g,x,y,z):
    for base,height,r,c in ((0,.008,.025,BLACK),(.008,.048,.041,WHITE),
                          (.032,.039,.042,BLUE),(.048,.051,.041,HONEY),(.051,.052,.037,GREEN)):
        g.tube("ink",(x,y+base,z),(x,y+height,z),r,20,c)


def loop(g,r,y,center,span,thick,color):
    for j in range(20):
        def point(i):
            a=i*pi/10
            return (center+r*sin(a),y+r*cos(a),span)
        line(g,point(j),point(j+1),thick,color)


def tray():
    g=Mesh()
    box(g,0.,.032,0.,.55,.04,.34,BLACK)
    for d in (-1,1):
        box(g,0.,.057,d*.168,.55,.019,.01,HONEY)
        box(g,d*.272,.057,0.,.01,.019,.34,HONEY)
        box(g,d*.190,.010,0.,.027,.021,.30,BLACK)
        cup(g,.135,.053,d*.071)
    x=-.097
    for y,h,r,c in ((.053,.061,.06,BLACK),(.061,.12,.082,BLUE),(.120,.151,.078,BLUE),
                    (.151,.157,.067,HONEY),(.157,.17,.049,BLUE),(.17,.183,.013,HONEY)):
        g.tube("ink",(x,y,0.),(x,h,0.),r,24,c)
    for i in range(13):
        a,b=(k*pi/13. for k in (i,i+1))
        line(g,(x+.075*cos(a),.14+.11*sin(a),0),(x+.075*cos(b),.14+.11*sin(b),0),.008,BAMBOO)
    line(g,(x+.064,.091,0.),(x+.121,.144,0.),.017,BLUE)
    return g


def blade(long=True,open_blade=False):
    g=Mesh()
    start=-.388 if long else -.203
    width=.023 if long else .018
    h=start+.207 if long else start+.099
    line(g,(start,0,0),(h,0,0),.019,INDIGO)
    if long:
        g.tube("ink",(h,0,0),(h+.014,0,0),.062,20,HONEY)
    for i in range(11):
        x=start+(h-start)*(i+.3)/11.
        line(g,(x,-.009,-.017),(x+.011,.012,-.017),.004,WHITE)
        line(g,(x,.012,.017),(x+.011,-.009,.017),.004,WHITE)
    length=.636 if long else .265
    for i in range(12):
        def point(k):
            return (h+.006+length*k/12,.042*(k/12)**2,0.)
        shade=STEEL if open_blade else INDIGO if long else MULBERRY
        line(g,point(i),point(i+1),width if not open_blade else .013,shade)
        if open_blade:
            a,b=point(i),point(i+1)
            line(g,(a[0],a[1]-.012,.0),(b[0],b[1]-.012,.0),.003,WHITE)
    for x in (start,h+.034,h+length*.98):
        y=.04 if x>h+.10 else 0.
        line(g,(x,y,0.),(x+.014,y,.0),width+.002,HONEY)
    return g


def cord():
    g=Mesh()
    for offset in (-.014,.0,.014):
        for i in range(24):
            def point(k):
                a=pi*k/12
                return .066*sin(a),.039*cos(a),offset
            line(g,point(i),point(i+1),.007,BAMBOO)
    for d in (-1,1):
        line(g,(0,-.03,0),(d*.022,-.116,.01),.007,BAMBOO)
    return g


def vault():
    g=Mesh()
    box(g,0.,0.,0.,.993,.046,.183,BLACK)
    for side in (-1,1):
        box(g,0.,.043,side*.093,.996,.076,.018,MULBERRY)
        box(g,0.,.082,side*.093,.996,.007,.019,HONEY)
        box(g,side*.493,.043,0.,.016,.073,.18,BLACK)
        box(g,side*.211,.033,0.,.020,.026,.17,BAMBOO)
        box(g,side*.349,-.325,0.,.041,.638,.120,BLACK)
        box(g,side*.349,-.621,0.,.082,.050,.285,MULBERRY)
    return g


def letter():
    g=Mesh()
    box(g,0.,0.,0.,.226,.006,.157,WHITE)
    for j in range(9):
        for i in range((j*3)%4+4):
            x=.078-.019*j
            z=.061-i*.016
            line(g,(x,.004,z),(x+(i%3-1)*.007,.004,z-.009),.002,BLACK)
    box(g,-.087,.004,-.052,.024,.003,.021,MULBERRY)
    return g


def motions():
    """Hands joined for ropes, handover, deep bow and reading the letter."""
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for i in range(300):
        if i<64:
            # Bound wrists, little strength to raise the sword.
            raise_hand=smooth(i,1,30)-smooth(i,33,60)
            lean=.22+.049*(1.-raise_hand)
            head=.21-.09*raise_hand
            gap=5.
            center=(25.,55.+10.*raise_hand)
        elif i<120:
            bow=smooth(i,64,92)-smooth(i,97,119)
            lean=.041+.664*bow
            head=.081+.19*bow
            gap=14.
            center=(10.+13.*bow,55.-12.*bow)
        elif i<200:
            out=smooth(i,120,160)
            down=smooth(i,163,199)
            lean=.057+.15*out+.15*down
            head=.12+.041*out+.19*down
            gap=12.+3.*out
            center=(17.+19.*out+3.*down,66.+11.*out-15.*down)
        elif i<250:
            read=smooth(i,200,230)
            lean=.084
            head=.11+.165*read
            center=(18.+13.*read,66.+18.*read)
            gap=9.
        else:
            raise_hand=smooth(i,250,299)
            lean=.061
            head=.147-.089*raise_hand
            center=(19.+21.*raise_hand,65.+13.*raise_hand)
            gap=6.
        world={};goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            a={"spine":-lean,"head":-head}.get(name,0.)
            if a:
                rot=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),a)@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(rot/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1 if name[-1]=="F" else -1
                x,y=center
                if i>=250 and side==-1:x,y=21.,60.
                hands(b,named,(local_matrix(key)@p)[3,:3],np.array([x,y,gap*side]),goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            rows[j].append(key)
            world[b["id"]]=local_matrix(key)@p
    return motion_bytes(parts,rows)


ART={"tray":tray,"sword":blade,"steel":lambda:blade(True,True),"knife":lambda:blade(False),
     "cord":cord,"vault":vault,"letter":letter}


def build(root):
    for name,source in ART.items():
        save(root,"goroso_dawn_"+name,precise(source()))
    write(root/"goroso_dawn_hand.mot",motions())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
