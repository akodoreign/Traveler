"""Carved cedar screen, reed sleeping mat, wax crest and sword for M550."""
from math import pi,sin,cos
from random import Random

import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box,plane,precise
from quarry_motion import blend
from ushimo_motion import hands

CEDAR=(119,66,46)
GRAIN=(159,91,56)
DARK=(64,43,39)
PAPER=(231,209,162)
RICE=(251,239,206)
SILK=(116,146,175)
BLUE=(42,70,95)
INK=(25,31,36)
TEA=(204,159,96)
PALE=(221,199,162)


def guest():
    g=Mesh()
    # Coordinates relative to the front edge of the existing screen. The
    # backs and solid tatami support remain the collision authority.
    for k in range(4):
        x=-1.3125+.875*k
        box(g,x,.771,-.017,.854,1.456,.02,PAPER if k%2 else (240,215,168))
        for v in range(1,4):
            box(g,x-.438+.219*v,.83,-.033,.012,1.31,.018,TEA)
    for i in range(8):
        box(g,0,.186+i*.185,-.035,3.552,.014,.019,TEA)
    for j in range(5):
        x=-1.75+.875*j
        box(g,x,.78,-.022,.053,1.60,.086,CEDAR)
        box(g,x-.017,.78,-.067,.006,1.58,.008,GRAIN)
    for y,h in ((.052,.115),(.151,.034),(1.515,.067),(1.578,.042)):
        box(g,0,y,-.031,3.593,h,.095,DARK if h<.05 else CEDAR)
    box(g,0,.253,-.052,3.52,.166,.034,BLUE)
    for side in (-1,1):
        box(g,1.743*side,.751,.283,.055,1.512,.621,CEDAR)
        box(g,1.746*side,.756,.286,.061,1.349,.429,PALE)
        for y in (.157,.46,.762,1.068,1.375):
            box(g,1.75*side,.007+y,.27,.074,.019,.465,GRAIN)
    # Side cladding on the existing half-metre pedestal.
    box(g,0,.26,-.506,1.575,.512,.051,CEDAR)
    for d in (-1,1):
        box(g,.772*d,.243,-.26,.035,.509,.492,DARK)
        for y in (.078,.399):box(g,0,y,-.524,1.578,.032,.046,DARK)
        box(g,.722*d,.464,-.536,.066,.067,.045,TEA)
        box(g,.728*d,.559,-.295,.068,.072,.496,BLUE)
    box(g,0,.539,-.293,1.505,.064,.484,PALE)
    for n in range(31):
        box(g,-.654+n*.0436,.576,-.292,.039,.014,.477,(213,195,156) if n%2 else (203,184,146))
    # Folded linen pillow.
    for i in range(4):
        box(g,-.494,.598+.023*i,-.283,.232-.012*i,.032,.426-.021*i,RICE if i==3 else PAPER)
    for d in (-1,1):box(g,-.49,.669,-.28+.138*d,.203,.018,.012,SILK)
    return g


def crest(g,x,y,z):
    # A white wax seal pressed with a fan, separate from the red court seal.
    for i in range(16):
        a=i*pi/8;b=(i+1)*pi/8
        r=.038
        plane(g,[(x,y,z),(x+r*sin(a),y,z+r*cos(a)),(x+r*sin(b),y,z+r*cos(b))],(255,251,232))
    for j in range(-2,3):
        a=j*.51
        line(g,(x,y+.002,z-.006),(x+.024*sin(a),y+.002,z+.023*cos(a)),.0018,(106,126,143))
    box(g,x,y+.003,z-.011,.006,.003,.013,BLUE)


def letter():
    g=Mesh()
    box(g,0,0,0,.231,.009,.139,PAPER)
    box(g,0,.005,0,.224,.006,.135,RICE)
    for side in (-1,1):line(g,(0,.01,0),(side*.108,.01,.06),.0015,TEA)
    box(g,.003,.012,0,.009,.004,.143,SILK)
    crest(g,.003,.016,.004)
    return g


def text():
    g=Mesh()
    rng=Random(3027)
    box(g,0,0,0,.319,.006,.233,RICE)
    for d in (-1,1):box(g,d*.093,.004,0,.002,.003,.233,PAPER)
    for j in range(9):
        for n in range(6 if j==8 else 8):
            x=.129-j*.030
            z=.078-n*.022-(.056 if j==8 else 0)
            c=BLUE if j==8 else INK
            for a in range(3):
                line(g,(x-.007,.006,z-.006+.005*a),
                     (x+rng.uniform(.002,.009),.006,z+.005*a-.006),.0014,c)
            line(g,(x,.007,z-.008),(x+rng.uniform(-.006,.006),.007,z+.008),.0013,c)
    return g


def sword():
    g=Mesh()
    box(g,-.082,0,0,.211,.031,.029,BLUE)
    for i in range(8):
        x=-.172+.022*i
        line(g,(x-.01,.016,-.012),(x+.01,.016,.012),.003,PALE)
        line(g,(x-.01,.016,.012),(x+.01,.016,-.012),.003,PALE)
    box(g,.021,0,0,.021,.076,.061,DARK)
    for d in (-1,1):box(g,.022+.011*d,0,0,.004,.054,.055,TEA)
    for i in range(18):
        def p(t,h):
            return (.034+.635*t,.041*t*t+h,0.)
        a=i/18;b=(i+1)/18
        plane(g,[p(a,-.015),p(a,.018),p(b,.018),p(b,-.015 if i<17 else .014)],(161,190,207))
        line(g,p(a,.017),p(b,.017),.0025,(248,247,217))
        line(g,p(a,.002),p(b,.002),.004,(192,207,212))
    return g


def cloth():
    g=Mesh()
    for i in range(3):
        box(g,.004*i,.017*i,-.004*i,.107,.019,.074,RICE if i else PAPER)
    return g


def oil():
    g=Mesh()
    for i,(y,w,h) in enumerate(((.011,.061,.02),(.043,.078,.049),(.077,.042,.028),(.092,.034,.013))):
        box(g,0,y,0,w,h,w,TEA if i==3 else BLUE if i!=1 else SILK)
    return g


def hands_and_cloth():
    """Kneeling grip, wiping strokes, lay-down and the first reading."""
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for i in range(266):
        folding=i>=132
        wipe=.5-.5*cos(pi*4.0*min(i,95)/95.)
        lay=smooth(i,96,131) if not folding else 0.
        read=smooth(i,132,218) if i<220 else 0.
        bow=smooth(i,220,265)
        world={};targets={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            k=b["keys"][2360]
            k=blend(k,k,0.)
            angle={"spine":-.11-.331*lay,"head":-.204-.112*(1.-read)-.217*bow}.get(name,0.)
            if angle:
                a=(local_matrix(k)@p)[:3,:3]
                rot=a@matrix(np.array([0.,0.,1.]),angle)@np.linalg.inv(p[:3,:3])
                k["q"]=quaternion(rot/np.array(k["s"])[:,None])
            if name.startswith("upper"):
                side=1 if name[-1]=="F"else -1
                shoulder=(local_matrix(k)@p)[3,:3]
                goal=([32.-5.*read-17.*bow,36.+3.3*read-16.*bow,9.1*side] if folding else
                      [20.+6.*lay,31.-24.*lay,17.]if side>0 else
                      [23.+3.*lay,32.-24.*lay,-18.+19.*wipe])
                hands(b,named,shoulder,np.array(goal),targets)
            if name in targets:k["q"]=quaternion((targets[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            world[b["id"]]=local_matrix(k)@p
            rows[j].append(k)
    return motion_bytes(parts,rows)


ART={"screen":guest,"seal":letter,"letter":text,"sword":sword,"rag":cloth,"oil":oil}


def build(root):
    for name,source in ART.items():save(root,"pavilion_"+name,precise(source()))
    write(root/"pavilion_fold.mot",hands_and_cloth())
