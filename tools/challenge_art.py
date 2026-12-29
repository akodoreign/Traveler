"""Three cups, a bound copy and the folded Kakita challenge in Lady Sanae's rooms."""
from math import pi, sin, cos
from random import Random

import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box, plane, precise
from quarry_motion import blend
from ushimo_motion import hands

CRIMSON=(171,37,22)
BRICK=(121,20,31)
WAX=(241,93,38)
INDIGO=(33,55,76)
INK=(50,39,44)
WOOD=(103,54,41)
GOLD=(224,166,73)
HEMP=(217,192,143)
PAPER=(249,238,213)


def stamp(m,x,y,z):
    for j,(r,c) in enumerate(((.041,BRICK),(.038,CRIMSON),(.032,WAX),(.03,CRIMSON))):
        pts=[]
        for i in range(20):
            a=i*pi/10
            pts.append((x+r*sin(a),y+.0015*j,z+r*cos(a)))
        plane(m,pts,c)
    for j in range(-2,3):
        line(m,(x,y+.008,z-.011),(x+.021*sin(j*.54),y+.008,z+.018*cos(j*.54)),.0018,HEMP)


def folded():
    m=Mesh()
    for i in range(4):
        box(m,0,.003*i,0,.256,.003,.158,HEMP if i==0 else PAPER)
    for d in (-1,1):
        line(m,(d*.125,.013,.074),(0.,.013,-.018),.001,HEMP)
        box(m,d*.005,.013,0.,.004,.002,.164,BRICK)
    stamp(m,0,.017,0)
    return m


def open_letter():
    m=Mesh()
    rng=Random(6771)
    box(m,0.,0.,0.,.331,.005,.245,PAPER)
    for i in (-1,0,1):
        box(m,.082*i,.003,0.,.0015,.002,.244,HEMP)
    for i in range(10):
        for j in range(5 if i==9 else 8):
            x=.141-i*.031
            z=.093-.024*j-(.021 if i==9 else 0.)
            for p in range(3):
                a=z+(p-1)*.006
                line(m,(x-.007,.005,a),(x+rng.uniform(.003,.01),.005,a+rng.uniform(-.005,.005)),.0018,INK)
            line(m,(x+.003,.006,z-.009),(x-.002,.006,z+.008),.0013,INK)
    box(m,-.14,.006,-.085,.031,.002,.032,CRIMSON)
    for i in (-1,1):
        box(m,-.14,.008,-.085+.009*i,.022,.002,.002,PAPER)
        box(m,-.14+.009*i,.008,-.085,.002,.002,.022,PAPER)
    return m


def book():
    m=Mesh()
    box(m,0.,0.,0.,.271,.033,.184,HEMP)
    for i in range(6):
        box(m,0.,-.012+.005*i,0.,.273,.002,.186,PAPER)
    for d in (-1,1):
        box(m,0.,d*.019,0.,.284,.005,.195,INDIGO)
    box(m,.082,.023,.015,.034,.003,.118,PAPER)
    for i in range(5):
        line(m,(.074,.026,-.025+i*.019),(.09,.026,-.025+i*.019),.002,INK)
    for i in range(4):
        box(m,-.13,.0,-.07+i*.045,.031,.047,.004,GOLD)
    return m


def seat():
    m=Mesh()
    for i,(y,w,c) in enumerate(((.036,.414,INDIGO),(.065,.424,GOLD),(.079,.42,INDIGO),(.102,.40,(65,85,116)))):
        box(m,0,y,0,w,.055 if i==0 else .017,w,c)
    return m


def motions():
    """Pour, offer the book with a bow, hold it back, unfold the letter."""
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for i in range(321):
        seated=i<80
        if seated:
            high=smooth(i,0,21)-smooth(i,46,79)
            lean=.155+.098*high
            head=.23
            center=(36.+5.*high,39.+11.*high)
            gap=7.
        else:
            out=smooth(i,80,129)
            bow=smooth(i,131,159)-smooth(i,159,189)
            lower=smooth(i,190,223)
            up=smooth(i,224,256)
            away=smooth(i,257,279)
            nod=smooth(i,280,299)-smooth(i,299,320)
            lean=.092*out+.409*bow-.056*lower+.092*nod
            head=.12+.095*out+.103*up
            center=(15.+18.*out+6.*bow-12.*lower+3.*up-17.*away,
                    65.+9.*out-13.*bow-2.*lower+13.*up-23.*away)
            gap=10.+3.*away
        world={};goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2360 if seated else 2186]
            key=blend(base,base,0.)
            t={"spine":-lean,"head":-head}.get(name,0.)
            if t:
                a=(local_matrix(key)@p)[:3,:3]
                rot=a@matrix(np.array([0.,0.,1.]),t)@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(rot/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                loc=(local_matrix(key)@p)[3,:3]
                hands(b,named,loc,np.array([*center,gap*(1 if name[-1]=="F" else -1)]),goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


ART={"seal":folded,"letter":open_letter,"play":book,"seat":seat}


def build(root):
    for name,source in ART.items():
        save(root,"masanori_"+name,precise(source()))
    write(root/"masanori_hand.mot",motions())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
