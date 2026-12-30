"""The names board and a measured first draw on the Kakita school floor."""
from math import pi, sin, cos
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
from white_sand_motion import legs, bokken

LACQUER=(69,28,21)
CEDAR=(138,70,37)
GILT=(222,167,73)
PAPER=(250,231,183)
INK=(29,39,60)
THATCH=(197,143,64)


def roll():
    g=Mesh()
    box(g,0.,0.,-.027,.738,.463,.054,CEDAR)
    for d in (-1.,1.):
        box(g,0.,d*.217,-.047,.75,.034,.048,LACQUER)
        box(g,.351*d,0.,-.048,.027,.447,.046,LACQUER)
        for side in (-1.,1.):
            box(g,.349*d,.216*side,-.073,.044,.039,.005,GILT)
    # Place the new name on a lighter strip below the earlier inscriptions.
    for j in range(4):
        y=.143-.095*j
        box(g,0.,y,-.056,.653,.084,.006,PAPER if j==3 else (213,180,135))
        if j<3:
            for i in range(10+2*j):
                x=-.275+i*.040
                for dy in (0.,.018):
                    line(g,(x,y+.011-dy,-.060),(x+.017+.007*cos(i*4),y+.014-dy,-.060),.0028,(125,84,52))
                line(g,(x+.007,y+.022,-.060),(x+.011,y-.017,-.060),.0028,(125,84,52))
        box(g,.295,y,-.060,.033,.032,.004,(164,45,28))
        box(g,.292,y,-.063,.013,.011,.003,PAPER)
    glyph={"K":["0400","440240"],"A":["002440","1141"],"T":["0444","2420"],"R":["0004444202","2240"],
           "I":["0444","2420","0040"],"S":["440402424000"],"E":["44040040","0232"],"N":["00044044"]}
    for j,ch in enumerate("KAKITA RENSEI"):
        for seq in glyph.get(ch,[]):
            pts=[(-.282+j*.043+int(x)*.0075,-.163+int(y)*.010,-.062)
                 for x,y in zip(seq[::2],seq[1::2])]
            for a,b in zip(pts,pts[1:]):
                line(g,a,b,.0034,INK)
    return g


def broom():
    g=Mesh()
    line(g,(-.288,0.,0.),(.755,0.,0.),.013,CEDAR)
    for i in range(7):
        x=-.249+.136*i
        line(g,(x,0.,0.),(x+.008,0.,0.),.014,THATCH)
    for j in range(31):
        a=(j-15)*.0041
        z=(j%4-1.5)*.011
        line(g,(.635,a*.25,z*.44),(.889,a,z),.009,(178+j%5*8,125+j%6*7,58+j%3*8))
    for x in (.685,.7,.749):
        line(g,(x,0.,0.),(x+.011,0.,0.),.035+(x-.68)*.151,LACQUER)
    return g


def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for i in range(282):
        teacher=i<128
        sweep=sin(i*.078)*(1.-smooth(i,86,122)) if teacher else 0.
        draw=0. if teacher else smooth(i,128,200)
        settle=0. if teacher else smooth(i,199,268)
        fast=sin(pi*draw)
        world,out={},{}
        for j,b in enumerate(parts):
            n=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            parent=world.get(b["parent"],np.eye(4))
            if n in ("pelvis","sheathed"):
                key["p"][1]-=1.5 if teacher else 4.+1.2*fast
            pitch={"spine":(-.182+.152*smooth(i,90,124))if teacher else -.064-.045*fast,
                   "head":-.128 if teacher else -.037}.get(n)
            if pitch:
                v=(local_matrix(key)@parent)[:3,:3]
                v=v@matrix(np.array([0.,0.,1.]),pitch)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(v/np.array(key["s"])[:,None])
            if n.startswith(("upper","thigh")):
                side=1. if n[-1]=="F"else -1.
                pos=(local_matrix(key)@parent)[3,:3]
                if n.startswith("upper"):
                    if teacher:
                        # F is the lower hand. Sweep the head of the brush across the boards.
                        target=np.array([17.+side*3.,81.-side*8.,side*3.+sweep*(5.+side*4.)])
                    else:
                        angle=-.626+1.693*draw-.651*settle
                        centre=np.array([10.3+11.4*draw+2.8*fast,63.5+29.5*draw-11.*settle,13.4*(1.-draw)])
                        target=centre-side*np.array([5.1*cos(angle),5.1*sin(angle),-1.2])
                    hands(b,named,pos,target,out)
                else:
                    legs(named,b,pos,np.array([side*(3.3 if teacher else 9.),5.4,side*8.1]),out)
            if n in out:
                key["q"]=quaternion((out[n]@np.linalg.inv(parent))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[j].append(key)
    return motion_bytes(parts,rows)


FORMS={"roll":roll,"broom":broom,"oak":bokken}


def build(root):
    for key,make in FORMS.items():
        save(root,"dojo_"+key,precise(make()))
    write(root/"dojo_first.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
