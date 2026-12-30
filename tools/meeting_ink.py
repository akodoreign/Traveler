"""Hand-painted coastlines, a go stone and personal possessions at the crossroads."""
from math import cos,sin,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box,precise
from quarry_motion import blend
from ushimo_motion import hands

PAPER=(241,219,176)
RED=(155,53,27)
INK=(39,36,47)
NAVY=(50,77,103)
SEA=(69,116,121)
WAX=(209,155,69)
TAU=2.*pi


def stroke(g,pts,c=INK,r=.0017,h=.004):
    for p,q in zip(pts,pts[1:]):
        line(g,(p[0],h,p[1]),(q[0],h,q[1]),r,c)


def sheet():
    g=Mesh()
    box(g,0.,0.,0.,.417,.005,.305,PAPER)
    for side in (-1.,1.):
        x=.197*side
        line(g,(x,.002,-.161),(x,.002,.161),.009,WAX)
        line(g,(x,.002,-.147),(x,.002,.147),.0096,(136,64,34))
        stroke(g,[(x*.928,side*.137),(x*.928,-side*.137)],RED)
        stroke(g,[(-.181,.138*side),(.181,.138*side)],RED)
    shore=[(-.112,-.132),(-.095,-.06),(-.071,-.037),(-.089,-.01),(-.061,.066),
           (-.066,.087),(-.036,.108),(-.024,.135)]
    for i in range(3):
        stroke(g,[(x-i*.007,z)for x,z in shore],SEA,.002 if not i else .001)
    for i in range(18):
        x,z=-.173+.011*(i%3),-.121+.037*(i//3)
        stroke(g,[(x,z),(x+.008,z+.004),(x+.014,z)],SEA,.0009)
    for i in range(7):
        x,z=-.074+.035*i,-.101+.022*sin(i*2.34)
        stroke(g,[(x,z),(x+.011,z-.02),(x+.019,z-.006),(x+.024,z-.016),(x+.031,z)],NAVY,.0013)
    for i in range(8):
        a=i*pi*.25+.15
        route=[(.04+.107*u*cos(a)+.008*sin(7.*u),.095*u*sin(a)-.007*sin(11.*u))
               for u in [.143,.283,.512,.711,.894,1.]]
        stroke(g,route,RED if i%3 else INK,.0017)
        x,z=route[-1]
        box(g,x,.004,z,.014,.004,.012,RED if i%2 else INK)
    stroke(g,[(.04+.018*cos(i*pi/10.),.018*sin(i*pi/10.))for i in range(21)],RED,.0024)
    return g


def rounded(g,x,y,z,r,h,c):
    for i in range(18):
        for j in range(7):
            quad=[]
            for k,l in ((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
                u=k*TAU/18.
                v=(l/7.-.5)*pi
                quad.append((x+r*cos(v)*sin(u),y+h*sin(v),z+r*cos(v)*cos(u)))
            g.quad("ink",quad,col=c)


def stone():
    g=Mesh()
    rounded(g,0.,0.,0.,.025,.012,(32,30,43))
    rounded(g,.006,.011,.006,.005,.0012,(161,168,183))
    return g


def book():
    g=Mesh()
    for side in (-1.,1.):
        box(g,.071*side,-.008,0.,.142,.008,.19,NAVY)
        box(g,.07*side,.001,0.,.132,.013,.179,PAPER)
        for i in range(6):
            x=(.018+.02*i)*side
            for j in range(8):
                z=-.071+j*.019
                stroke(g,[(x-.005,z),(x+.005,z+.001),(x,z+.009)],INK,.0011,.009)
    line(g,(0.,.006,-.086),(0.,.006,.098),.003,RED)
    return g


def cup():
    g=Mesh()
    shape=[(.012,0.),(.033,.006),(.039,.023),(.057,.051),(.057,.057),(.053,.055),(.033,.021),(.001,.018)]
    for i in range(26):
        for j,c in enumerate([NAVY,(207,221,223),(251,251,246),NAVY,(251,251,246),(235,238,240),(189,203,209)]):
            quad=[]
            for k,l in ((i,j),(i,j+1),(i+1,j+1),(i+1,j)):
                a=k*TAU/26.
                r,y=shape[l]
                quad.append((r*sin(a),y,r*cos(a)))
            g.quad("ink",quad,col=c)
    return g


def ember():
    g=Mesh()
    line(g,(-.091,0.,0.),(.042,0.,0.),.01,INK)
    for i in range(4):
        a=i*pi*.5
        line(g,(.029,0.,0.),(.092,.02*cos(a),.02*sin(a)),.005,INK)
    rounded(g,.071,0.,0.,.022,.021,(222,71,26))
    rounded(g,.073,.015,0.,.012,.011,(255,213,84))
    return g


def crate():
    g=Mesh()
    for row in range(2):
        for col in range(2):
            x,z=(row-.5)*.431,(col-.5)*.494
            box(g,x,0.,z,.415,.184,.448,(143,81,41))
            for i in range(4):
                for j in range(4):
                    box(g,x+(i-1.5)*.09,.126,z+(j-1.5)*.1,.087,.105,.094,
                        (53+(i*13+j*19)%39,128+(j*23+i*8)%52,107+(j*17+i*11)%34))
            for i in (-1.,1.):
                box(g,x+.201*i,.094,z,.024,.13,.435,(103,54,36))
                box(g,x,.094,z+.213*i,.409,.13,.024,(108,61,34))
                line(g,(x+.095*i,.19,z-.223),(x+.095*i,.19,z+.223),.011,(195,151,85))
    return g


def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for i in range(480):
        shot,i0=divmod(i,60)
        t=smooth(i0,2,54)
        pulse=sin(pi*t)
        pitch,turn=0.,0.
        if shot==0:
            pitch=.023*pulse
            turn=.111*t
            wrist=lambda s:(9.,60.+.5*pulse,17.*s)
        elif shot==1:
            pitch=-.237*t
            wrist=lambda s:(20.+5.*t,73.+3.*t,s*(6.+7.*t))
        elif shot==2:
            pitch=-.277*t
            wrist=lambda s:(14.+17.*t,80.+5.*pulse-1.*t,11.-11.*t)if s>0 else(9.,63.,-16.)
        elif shot==3:
            pitch=-.291*t
            wrist=lambda s:(22.,72.+8.*t,9.*s)
        elif shot==4:
            pitch=-.12*t
            wrist=lambda s:(19.+2.*t,68.+13.*t,8.-4.*t)if s>0 else(7.,60.,-17.)
        elif shot==5:
            turn=-.119*t
            wrist=lambda s:(18.+4.*t,69.+16.*t,12.)if s>0 else(9.,59.,-14.)
        elif shot==6:
            turn=.102*t
            wrist=lambda s:(12.+13.*t,66.+11.*t,16.*s)if s>0 else(13.,62.,-13.)
        else:
            pitch=-.189*pulse
            wrist=lambda s:(12.,64.,11.*s)
        world,out={},{}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            if name in ("head","spine"):
                a=(local_matrix(key)@p)[:3,:3]
                rotation=a@matrix(np.array([0.,0.,1.]),pitch*(.75 if name=="head"else .25))
                if name=="head":rotation=rotation@matrix(np.array([0.,1.,0.]),turn)
                key["q"]=quaternion((rotation@np.linalg.inv(p[:3,:3]))/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                pos=(local_matrix(key)@p)[3,:3]
                hands(b,named,pos,np.array(wrist(1. if name[-1]=="F"else -1.)),out)
            if name in out:key["q"]=quaternion((out[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


FORMS={"paper":sheet,"stone":stone,"book":book,"cup":cup,"ember":ember,"jade":crate}


def build(root):
    for key,make in FORMS.items():
        save(root,"eight_"+key,precise(make()))
    write(root/"eight_ink.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
