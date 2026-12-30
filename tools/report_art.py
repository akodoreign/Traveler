"""A campaign board for the two camps and the witnesses movements."""
from math import sin, cos, pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import line
from payroll_props import box, precise

TAU = 2.*pi
WOOD = (162,107,62)
CORD = (194,145,81)
RED = (145,33,20)
GOLD = (228,180,92)
INK = (39,26,31)
BONE = (224,217,174)



BLUE=(65,112,176)
IRON=(71,55,70)
PAPER=(212,186,134)


def board():
    g=Mesh()
    for x in (-.334,.334):
        for z in (-.169,.169):
            box(g,x,.333,z,.043,.666,.043,INK)
            box(g,x,.076,z,.056,.03,.056,RED)
            box(g,x,.598,z,.056,.03,.056,RED)
        box(g,x,.123,0.,.032,.031,.33,RED)
    box(g,0.,.692,0.,.816,.049,.428,INK)
    box(g,0.,.712,0.,.824,.012,.436,RED)
    box(g,0.,.721,0.,.755,.005,.383,PAPER)
    for side in (-1.,1.):
        x=.374*side
        line(g,(x,.738,-.189),(x,.738,.189),.018,BONE)
        for d in (-1.,1.):
            line(g,(x,.738,d*.191),(x,.738,d*.204),.012,INK)
    # A winding river, a ford and the two camp standards.
    for i in range(25):
        def p(j): return (.031*sin(j*.496),.725,-.185+.0148*j)
        line(g,p(i),p(i+1),.004,BLUE)
    box(g,.003,.731,-.006,.099,.011,.029,WOOD)
    for s,c in ((1.,BLUE),(-1.,IRON)):
        for i in range(7):
            x=s*(.072+.029*i)
            box(g,x,.726,-.008+.026*sin(i*.47),.012,.004,.005,INK)
        x=s*.214
        box(g,x,.737,.029,.058,.026,.069,INK)
        line(g,(x,.738,.03),(x,.851,.03),.0046,GOLD)
        box(g,x+.024*s,.816,.03,.046,.061,.006,c)
        box(g,x+.024*s,.816,.03,.016,.016,.009,BONE)
        for i in range(3):
            cx=s*(.132+i*.044)
            line(g,(cx-.018,.728,.10),(cx,.728,.132),.0038,WOOD)
            line(g,(cx,.728,.132),(cx+.018,.728,.10),.0038,WOOD)
    return g


FORMS=dict(board=board)


def poses():
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from foe_fidgets import motion_bytes
    from motfile import load
    from quarry_motion import blend
    from ushimo_motion import hands
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for i in range(320):
        head=turn=0.

        if i<60:
            # Quiet attention and Rensei's deferential bow.
            t=smooth(i,3,32)-smooth(i,40,59)
            lean=.027+.27*t
            head=.11+.11*t
            wrist=lambda side:(8.+4.*t,56.-5.*t,side*17.)
        elif i<124:
            # Sanae looking up at the speaker to her right.
            t=smooth(i,61,113)
            lean=.048
            head=.159-.28*t
            turn=-.997*t
            wrist=lambda side:(15.+4.*t,69.,side*6.)
        elif i<188:
            # The witness indicates the camps in turn with the same arm.
            t=smooth(i,125,154)
            u=smooth(i,157,185)
            lean=.043+.224*t
            head=.083+.236*t
            wrist=lambda side:(13.+21.*t,62.+15.*t,side*(17.-7.*u)) if side>0. else (13.,63.,-15.)
        elif i<253:
            # A figure held over each end of the scroll.
            t=smooth(i,188,230)
            lean=.043+.203*t
            head=.052+.3*t
            wrist=lambda side:(14.+17.*t,65.+11.3*t,side*(10.+8.*t))
        else:
            t=smooth(i,254,308)
            lean=.022+.067*t
            head=.122-.196*t
            turn=.757*t
            wrist=lambda side:(10.+9.*t,60.+7.*t,side*(17.-11.*t))
        world={};goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            if name in ("spine","head"):
                a=(local_matrix(key)@p)[:3,:3]
                rot=a@matrix(np.array([0.,0.,1.]),-lean if name=="spine"else head)
                if name=="head":rot=rot@matrix(np.array([0.,1.,0.]),turn)
                rot=rot@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(rot/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                loc=(local_matrix(key)@p)[3,:3]
                goal=wrist(1. if name[-1]=="F" else -1.)
                hands(b,named,loc,np.array(goal),goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


def build(root):
    from hoshi_roofs import write
    for key,make in FORMS.items():
        save(root,"report_"+key,precise(make()))
    write(root/"report_room.mot",poses())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
