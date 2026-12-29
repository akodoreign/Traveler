"""Brazier, blank sheet and white silk on the real upper hilt in the Doji court."""
from math import pi, sin, cos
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

BONE=(232,227,214)
SILK=(252,248,232)
PEARL=(202,212,222)
BLUE=(36,57,77)
LACQUER=(84,28,14)
ASH=(87,66,58)
METAL=(53,46,41)
GOLD=(199,138,62)
COAL=(168,43,17)


def hibachi():
    g=Mesh()
    for s in (-1,1):
        for t in (-1,1):
            line(g,(s*.122,.172,t*.122),(s*.173,.012,t*.173),.029,METAL)
            box(g,s*.174,.018,t*.174,.070,.028,.070,GOLD)
    for y,h,r,c in ((.095,.138,.173,METAL),(.142,.198,.22,LACQUER),(.17,.19,.229,GOLD),
                    (.198,.271,.247,METAL),(.269,.298,.264,GOLD),(.29,.30,.253,ASH),(.295,.306,.220,COAL)):
        g.tube("ink",(0,y,0),(0,h,0),r,32,c)
    for i in range(13):
        a=i*2*pi/13
        line(g,(.081*sin(a),.308,.081*cos(a)),(.211*sin(a),.322+.018*(i%2),.211*cos(a)),.03,
             ASH if i%2 else METAL)
        g.tube("ink",(.18*sin(a),.341,.18*cos(a)),(.18*sin(a),.347,.18*cos(a)),.012,7,(253,124,24))
    for s in (-1,1):
        for i in range(13):
            def ring(k):
                a=k*2*pi/13
                return (s*(.274+.024*sin(a)),.209+.07*sin(a),.07*cos(a))
            line(g,ring(i),ring(i+1),.011,GOLD)
    return g


def blank():
    g=Mesh()
    # A bare sheet with no ink, bindings or inscription.
    for i in range(5):
        x=-.144+.072*i
        y=.24*x*x
        box(g,x,y,0,.073,.006,.197,SILK)
    for s in (-1,1):
        line(g,(s*.179,.007,-.121),(s*.179,.007,.121),.011,GOLD)
        line(g,(s*.179,.007,-.108),(s*.179,.007,.108),.013,BONE)
    return g


def play():
    g=Mesh()
    box(g,0.,.0,0,.29,.042,.18,BONE)
    for s in (-1,1):box(g,0.,.021*s,0.,.294,.007,.185,BLUE)
    for i in range(4):
        x=-.13+i*.042
        box(g,x,.0,-.085,.004,.052,.023,GOLD)
    box(g,.073,.028,.011,.033,.003,.127,SILK)
    for i in range(5):
        z=.051-.019*i
        line(g,(.067,.031,z),(.079,.031,z),.0016,METAL)
        line(g,(.076,.031,z-.005),(.074,.031,z+.006),.0014,METAL)
    return g


def thread():
    g=Mesh()
    # The installed castle_sword_rest has paired scabbards. This sits over
    # the upper wooden grip, between the iron tsuba and the pommel.
    box(g,0,0,0,.216,.043,.059,PEARL)
    for i in range(8):
        x=-.092+i*.02625
        for rise in (-1,1):
            a=x-.013125; b=x+.013125
            pts=[(a,rise*.023,-.031),(b,rise*.023,.031),(b,-rise*.023,.031),
                 (a,-rise*.023,-.031),(a,rise*.023,-.031)]
            for j in range(4):
                p,q=pts[j:j+2]
                plane(g,[(v[0]+d*.0044,v[1],v[2]) for v,d in ((p,-1),(p,1),(q,1),(q,-1))],SILK)
    for x in (-.104,.104):
        box(g,x,0,0,.009,.05,.066,SILK)
    line(g,(.077,-.017,-.022),(.083,-.074,.011),.009,SILK)
    line(g,(.078,-.015,-.027),(.037,-.069,-.024),.008,SILK)
    return g


def flame():
    g=Mesh()
    for j in range(7):
        def at(k,t):
            r=[.056,.091,.038,0][t]
            return r*cos(k*2*pi/7)+.053*t*t/9,[0.,.061,.159,.261][t],r*sin(k*2*pi/7)
        for t in range(3):
            plane(g,[at(j,t),at(j+1,t),at(j+1,t+1),at(j,t+1)],[(255,238,116),(254,162,39),(237,69,11)][t])
    return g


def ember():
    g=Mesh()
    box(g,0,0,0,.015,.024,.012,(252,175,61))
    return g


def movement():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for i in range(251):
        seated=i>=161
        if seated:
            reach=smooth(i,161,206)-.3*smooth(i,228,250)
            center=(11.+23.*reach,23.+12.*reach)
            bend=.162+.128*reach
            gaze=.28+.121*reach
        else:
            down=smooth(i,0,55)
            extend=smooth(i,56,102)
            back=smooth(i,103,132)
            why=smooth(i,133,160)
            center=(19.+16.*down-5.*extend-13.*back,79.-33.*down+25.*extend-6.*back+13.*why)
            bend=.12+.453*down-.438*extend-.088*back
            gaze=.18+.21*down-.205*extend
        world={};goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            original=b["keys"][2360 if seated else 2186]
            key=blend(original,original,0.)
            a={"spine":-bend,"head":-gaze}.get(name,0.)
            if a:
                rot=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),a)@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(rot/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1 if name[-1]=="F"else -1
                x,y=center
                z=side*(11. if seated else 9.5)
                if seated and side<0:x,y,z=14.,20.,-15.
                if not seated and name=="upperN":y+=why*6.
                hands(b,named,(local_matrix(key)@p)[3,:3],np.array([x,y,z]),goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            rows[j].append(key)
            world[b["id"]]=local_matrix(key)@p
    return motion_bytes(parts,rows)


ART={"brazier":hibachi,"sheet":blank,"play":play,"silk":thread,"flame":flame,"ember":ember}


def build(root):
    for name,f in ART.items():
        save(root,"court_silk_"+name,precise(f()))
    write(root/"court_silk_hand.mot",movement())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
