"""Burnt pirate paper, a clean ward, and an ink course to the south isles."""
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

INK=(46,38,49)
CRIMSON=(139,36,25)
SAFFRON=(225,104,19)
ORANGE=(190,76,22)
GILT=(210,155,49)


def stroke(g, points, c, w=.0017, y=.0035):
    for a,b in zip(points,points[1:]):
        line(g,(a[0],y,a[1]),(b[0],y,b[1]),w,c)


def paper(clean):
    g=Mesh()
    leaf=(246,233,196) if clean else (193,154,111)
    end=.106
    box(g,0.,0.,0.,.216,.004,.097,leaf)
    if clean:
        for j,x in enumerate((-.083,-.068,.078,.095)):
            box(g,x,.0021,0.,.006 if j in (0,3) else .011,.002,.099,GILT)
        for z in (-.045,.045):
            box(g,0.,.0023,z,.211,.002,.0027,GILT)
        for x in (-.044,-.015,.021,.051):
            stroke(g,[(x-.008,-.018),(x+.008,-.021),(x,.024),(x+.013,.016)],ORANGE,.002)
            stroke(g,[(x-.011,.005),(x+.011,.001)],SAFFRON,.0025)
            stroke(g,[(x-.002,-.03),(x+.008,-.025)],SAFFRON)
        for j in range(9):
            t=pi*j/4.
            stroke(g,[(-.075+.007*cos(t),.008*sin(t)),(-.075+.016*cos(t),.019*sin(t))],ORANGE,.0013,.005)
    else:
        for i in range(16):
            x=.011*i-.094
            box(g,x,.0023,-.046+.0013*sin(i*7),.012,.0018,.005+.003*sin(i*4),(113,72,45))
        for x in (-.072,-.043,.022,.054,.085):
            stroke(g,[(x-.011,.016),(x+.009,.022),(x-.002,-.02),(x+.01,-.031)],INK,.002)
            stroke(g,[(x-.01,-.021),(x+.006,-.009)],INK,.0018)
        path=[(-.007+.021*cos(i*pi/9.),.002+.027*sin(i*pi/9.))for i in range(19)]
        stroke(g,path,CRIMSON,.0025,.005)
        stroke(g,[(-.071,.030),(.008,-.022),(-.015,.025),(.061,-.014)],CRIMSON,.0024,.006)
        stroke(g,[(-.011,.012),(-.018,-.012),(.026,.004),(-.011,.012)],CRIMSON,.0019,.006)
    for side in (-1.,1.):
        box(g,side*end,-.002,.0,.006,.007,.098,leaf)
    return g


def course():
    g=Mesh()
    for i in range(9):
        t=i/9.
        x=-.043+.135*t+.013*sin(6.*t)
        z=-.074+.135*t
        box(g,x,.006,z,.006,.002,.009,CRIMSON)
    stroke(g,[(.099+.031*cos(i*pi/12.),.052+.029*sin(i*pi/12.))
              for i in range(25)],CRIMSON,.0017,.006)
    return g


def pose():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for i in range(300):
        if i<60:
            hand=smooth(i,1,59)
            lean=.032+.121*hand
            head=.032+.128*hand
            gap=15.-7.*hand
            far=near=(11.+27.*hand,54.+21.*hand)
        elif i<144:
            lift=smooth(i,60,123)
            lean=.153-.116*lift
            head=.16+.18*lift
            gap=8.2
            far=near=(38.-12.*lift,75.+13.*lift)
        elif i<205:
            pale=smooth(i,145,181)
            lean=.037-.065*pale
            head=.34-.381*pale
            gap=8.2
            far=near=(26.-4.*pale,88.-7.*pale)
        elif i<250:
            bow=smooth(i,205,225)-smooth(i,226,249)
            lean=.039+.34*bow
            head=.031+.12*bow
            gap=13.
            far=near=(11.+14.*bow,54.-1.8*bow)
        else:
            mark=smooth(i,250,296)
            lean=.172+.095*mark
            head=.192+.098*mark
            gap=11.-5.*mark
            far=(30.+4.*mark,92.-1.7*mark)
            near=(15.,56.)
        world={};goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            angle={"spine":-lean,"head":-head}.get(name,0.)
            if angle:
                rot=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),angle)@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(rot/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1 if name[-1]=="F"else -1
                x,y=far if side>0 else near
                hands(b,named,(local_matrix(key)@p)[3,:3],np.array([x,y,gap*side]),goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if i>=250 and name=="handF":
                # Reach palm-down across the chart. Keep the near cuff
                # above the paper while the fingertips dip to the route.
                slope=.15+.123*mark
                dst=np.array([[-sin(slope),-cos(slope),0.],
                              [cos(slope),-sin(slope),0.],[0.,0.,-1.]])
                key["q"]=quaternion(dst@np.linalg.inv(p[:3,:3])/np.array(key["s"])[:,None])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


FORMS={"blot":lambda:paper(False),"ward":lambda:paper(True),"course":course}


def build(root):
    for kind,make in FORMS.items():
        save(root,"asahina_"+kind,precise(make()))
    write(root/"asahina_hands.mot",pose())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
