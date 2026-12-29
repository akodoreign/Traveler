"""Shinken’s fleet, the cabin and the damp screen in the hold."""
from math import cos, sin, pi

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

INK=(33,31,34)
WHITE=(245,240,218)
BRASS=(190,136,52)
RUST=(147,54,38)
GREY=(140,139,134)
WOOD=(171,104,58)
SOIL=(114,76,47)
BAND=(54,68,88)
SAND=(165,133,89)
BRIM=(179,147,85)


def stroke(g,pts,color,r):
    for a,b in zip(pts,pts[1:]):
        line(g,a,b,r,color)


def leaf(half):
    g=Mesh()
    x=.057*half
    box(g,x,0.,0.,.114,.003,.149,WHITE)
    box(g,x,.002,.000,.111,.001,.001,(195,167,135))
    for j in range(6):
        a=x+.041-.016*j
        for i in range(4+(j*5%8)):
            z=.063-.0112*i
            dx=.0028*sin(i*4.7+j*2.)
            stroke(g,[(a+dx,.0024,z),(a-dx,.0024,z-.004),(a+.002,.0024,z-.007)],INK,.0012)
            if not (i+j)%2:
                line(g,(a-.003,.0025,z-.001),(a+.004,.0025,z-.003),.001,INK)
    if half<0:
        box(g,-.099,.002,-.046,.019,.002,.023,RUST)
        box(g,-.096,.004,-.044,.009,.001,.008,WHITE)
    return g


def movements():
    """Offer and read the confession, bow, open the hand to the side."""
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for i in range(225):
        if i<70:
            reach=smooth(i,0,62)
            gap=9.+2.*reach
            lean=.041+.115*reach
            head=.077+.117*reach
            far,near=(12.+30.*reach,53.+24.*reach),None
        elif i<145:
            approach=smooth(i,72,121)
            lean=.156-.093*approach
            head=.191+.137*approach
            gap=10.75
            far,near=(42.-13.*approach,77.+8.*approach),None
        elif i<190:
            dip=smooth(i,145,164)-smooth(i,171,189)
            lean=.042+.413*dip
            head=.042+.186*dip
            gap=13.
            far,near=(10.+17.*dip,53.-2.*dip),None
        else:
            open_hand=smooth(i,190,220)
            lean=.063
            head=.112-.112*open_hand
            gap=12.+6.*open_hand
            far,near=(11.+22.*open_hand,52.+28.*open_hand),(13.,56.)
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
                x,y=(near or far) if side==-1 else far
                hands(b,named,(local_matrix(key)@p)[3,:3],np.array([x,y,gap*side]),goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            rows[j].append(key)
            world[b["id"]]=local_matrix(key)@p
    return motion_bytes(parts,rows)


def cabin():
    g=Mesh()
    for i in range(-1,2):
        box(g,1.27*i,-.009,0.,1.267,.023,1.96,SAND)
        for d in (-1.,1.):
            box(g,1.27*i+.621*d,.001,0.,.024,.009,1.96,BAND)
    for j in range(11):
        x=.352*(j-5)
        box(g,x,1.033,.979,.35,2.066,.05,WHITE)
        box(g,x,.26,.934,.35,.52,.052,WOOD)
        box(g,x+.175,1.034,.934,.024,2.067,.044,INK)
        for i in range(4):
            line(g,(x-.152+i*.072,.533,.934),(x-.152+i*.072,2.05,.934),.006,WOOD)
    for i in range(10):
        box(g,0.,.541+i*.167,.914,3.89,.012,.024,WOOD)
    box(g,0.,.498,.894,3.89,.042,.047,BAND)
    for i in range(-3,4):box(g,.598*i,.227,.881,.566,.348,.022,BAND)
    # A lacquered stand behind the open paper. Both hands are clear of the tray.
    box(g,.34,.343,.428,.85,.044,.49,INK)
    box(g,.34,.347,.428,.851,.007,.491,BRASS)
    for i in (-.294,.294):
        box(g,.34+i,.165,.428,.065,.31,.38,INK)
    for i in range(6):
        box(g,.51,.374+.007*i,.452,.235,.006,.179,WHITE)
    box(g,.51,.396,.452,.036,.051,.181,RUST)
    for j in range(3):
        line(g,(.204+j*.038,.38,.483),(.188+j*.033,.59,.49),.009,WOOD)
    g.tube("ink",(.22,.368,.483),(.22,.434,.483),.082,18,BAND)
    return g


def vessel():
    g=Mesh()
    t=[(-2.68,.025,1.18),(-1.81,.78,.75),(1.41,.77,.72),(2.61,.034,1.04)]
    for a,b in zip(t,t[1:]):
        x,w,h=a
        X,W,H=b
        skin=[(x,h,-w),(x,h,w),(X,H,W),(X,H,-W)]
        plane(g,skin,SAND)
        for d in (1.,-1.):
            for j in range(4):
                def at(x,w,h,k):
                    s=k*.25
                    return x*(.78+s*.22),h*s-.19*(1.-s),d*w*(.45+.55*s)
                face=[at(x,w,h,j),at(X,W,H,j),at(X,W,H,j+1),at(x,w,h,j+1)]
                plane(g,face[::int(d)],WOOD if j%2 else (105,62,36))
            for off in (0.,.19):
                line(g,(x,h+off,d*w),(X,H+off,d*W),.042,INK)
            for j in range(3):
                x0=x+(X-x)*j/3;h0=h+(H-h)*j/3;z0=d*(w+(W-w)*j/3)
                line(g,(x0,h0,z0),(x0,h0+.19,z0),.022,WOOD)
    line(g,(-.34,.62,0.),(-.34,4.19,0.),.055,WOOD)
    for d in (-2.32,2.185):
        line(g,(d,1.,0.),(-.34,3.91,0.),.013,INK)
    for i in range(8):
        def p(s,k):
            return (-.276+s*.88,1.411+k*.305,.272*sin(.42*k)+s*.34)
        face=[p(-1,i),p(1,i),p(1,i+1),p(-1,i+1)]
        for d in (-1,1):plane(g,face[::d],WHITE if i not in (1,6) else BAND)
        line(g,p(-1.18,i),p(1.18,i),.018,WOOD)
    line(g,p(-1.18,8),p(1.18,8),.025,WOOD)
    line(g,(1.32,.74,0.),(1.32,2.82,0.),.027,INK)
    box(g,1.53,2.414,0.,.39,.784,.02,RUST)
    box(g,1.53,2.517,0.,.087,.41,.03,BRASS)
    return g


def consignment():
    g=Mesh()
    box(g,0.,.056,0.,1.45,.112,.79,WOOD)
    for i in range(12):
        z=-.36+i*.063
        box(g,0.,.117,z,1.346,.014,.059,(121,76,45))
    for i in range(4):
        box(g,0.,.159+i*.052,.0,1.247,.046,.476,BAND)
        box(g,0.,.165+i*.052,.0,1.251,.022,.479,BRASS)
    box(g,0.,.337,0.,1.233,.014,.428,(47,81,94))
    for i,d in enumerate((-.46,.46)):
        box(g,d,.232,0.,.052,.24,.498,WHITE)
        box(g,d,.352,0.,.094,.009,.093,RUST)
        line(g,(d-.062,.352,-.076),(d+.062,.365,.072),.012,WHITE)
        line(g,(d+.062,.352,-.076),(d-.062,.365,.072),.012,WHITE)
    # Rainwater on the crate and a ring left by a bucket.
    for i in range(5):
        x=-.41+i*.201
        g.tube("ink",(x,.121,-.307),(x,.132,-.307),.017+i*.006,14,(102,65,40))
    return g


ART={"panel":cabin,"vessel":vessel,"cargo":consignment,"paper":lambda:leaf(-1),"other":lambda:leaf(1)}


def build(root):
    for name,source in ART.items():
        save(root,"pier_"+name,precise(source()))
    write(root/"pier_read.mot",movements())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
