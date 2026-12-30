"""West leaves, a linen wrap and the greeting at the Shrine of Osano-Wo."""
from math import sin,cos,pi,tau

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

IRON=(44,46,47)
GILT=(180,127,52)
WOOD=(89,52,30)


def boards(n):
    g=Mesh()
    span=1.433
    for i in range(9):
        color=tuple(a+(i*11%16)-7 for a in WOOD)
        x=(i+.5)*span/9
        box(g,0.,1.164,n*x,.063,2.322,span/9-.002,color)
        for j in range(5):
            a=sin(i+4*j)
            y=.312+(.376*j)+.073*a
            u=x+.044*cos(7*i+12*j)
            v=u+.0032*sin(i-j)
            for s in (-1,1):
                line(g,(s*.031,y-.16,n*u),(s*.031,y+.12,n*v),.0014,
                     (114,73,42)if j%2 else(65,35,22))
    for radius in (.061,span-.045):
        box(g,0.,1.171,n*radius,.093,2.327,.083,(70,40,28))
    for y in (.189,.893,2.094):
        box(g,0.,y,n*.722,.112,.093,1.414,(68,41,28))
        for d in (-1,1):
            box(g,d*.058,y,n*.545,.009,.073,1.082,IRON)
            for u in (.084,.427,.803,1.04,1.365):
                line(g,(d*.060,y,n*u),(d*.069,y,n*u),.012,GILT if u in (.084,1.365)else(122,105,72))
    for y in (.793,1.854):
        box(g,0.,y,n*(span-.039),.115,.107,.074,IRON)
        box(g,0.,y,n*(span-.074),.109,.026,.138,GILT)
    for d in (-1,1):
        for i in range(18):
            a=tau*i/18
            b=tau*(i+1)/18
            line(g,(d*.057,1.02+.068*sin(a),n*(1.228+.068*cos(a))),
                 (d*.057,1.02+.068*sin(b),n*(1.228+.068*cos(b))),.0075,GILT)
        box(g,d*.053,1.084,n*1.228,.026,.038,.027,IRON)
    return g


def pintle(n):
    g=Mesh()
    # A fixed leaf strap returns into the post. The moving straps overlap
    # the pin at each hinge throughout the swing.
    for y in (.189,.893,2.094):
        box(g,0.,y,n*-.081,.082,.111,.176,IRON)
        box(g,0.,y,n*-.138,.161,.182,.036,(60,48,39))
        line(g,(0.,y-.117,0.),(0.,y+.117,0.),.043,(69,65,59))
        for h in (-1,1):
            line(g,(0.,y+.101*h,0.),(0.,y+.124*h,0.),.047,GILT)
    return g


def sash():
    g=Mesh()
    for k in range(8):
        for i in range(44):
            q=[]
            for n,v in [(i,0.),(i,1.),(i+1,1.),(i+1,0.)]:
                a=n*tau/44
                t=k+v
                u=.104+.002*cos(a+1.5*k)
                y=-.061+.0153*t+.0045*sin(3*a+.24*t)+.008*cos(a)
                q.append((u*cos(a),y,.135*sin(a)))
            color=(233-k%2*15,219-k%2*13,184-k%2*11)
            g.quad("ink",q,col=color)
            g.quad("ink",q[::-1],col=color)
    for k in (1,2):
        x=.097-k*.002
        line(g,(x,.012,-.079+k*.012),(x+.014,-.041+k*.007,-.024),.014,(215,204,175))
    return g


def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for i in range(300):
        which,frame=divmod(i,60)
        t=smooth(frame,0,56)
        nod=sin(t*pi)
        turn=0.
        if which==0:
            push=smooth(frame,0,29)
            rest=smooth(frame,29,59)
            bend=.102+.175*push-.222*rest
            arm=lambda s:(26.+12.*push-27.*rest,80.-17.*rest,s*(20.+5.*push-12.*rest))
        elif which==1:
            bend=.045+.113*nod
            turn=-.052*t
            arm=lambda s:(15.,71.+7.*nod,-2.)if s>0 else(11.,60.,-15.)
        elif which==2:
            bend=.008+.165*nod
            turn=.14*t
            arm=lambda s:(13.+4.*nod,58.+9.*nod,14.*s)
        elif which==3:
            bend=.106*nod
            turn=-.243*t
            arm=lambda s:(11.+9.*t,63.+11.*t,15.+9.*t)if s>0 else(11.,63.,-13.)
        else:
            bend=.018+.087*nod
            turn=.129*nod
            arm=lambda s:(11.,63.,13.*s)
        world,out={},{}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            if name in ("head","spine"):
                r=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),-bend*(.48 if name=="head"else .52))
                if name=="head":r=r@matrix(np.array([0.,1.,0.]),turn)
                key["q"]=quaternion(r@np.linalg.inv(p[:3,:3])/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1. if name[-1]=="F"else -1.
                hands(b,named,(local_matrix(key)@p)[3,:3],np.array(arm(side)),out)
            if name in out:key["q"]=quaternion((out[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


FORMS={"south":lambda:boards(1.),"north":lambda:boards(-1.),
       "postS":lambda:pintle(1.),"postN":lambda:pintle(-1.),"linen":sash}


def build(root):
    for n,make in FORMS.items():
        save(root,"osano_"+n,precise(make()))
    write(root/"osano_welcome.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
