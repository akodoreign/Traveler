"""Dented leather packs, a writ, and a letter in the same hand."""
from math import pi,sin,cos
import numpy as np
from borders.mesh import Mesh
from court_frames import save,PROJECT
from payroll_props import box,precise
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from ushimo_motion import hands
from post_rise import brace
from valley_hands import rig
from quarry_motion import blend
from drop_soup_motion import matrix,quaternion,local_matrix,smooth
from foe_fidgets import motion_bytes

LEATHER=(120,66,46)
STRAP=(65,41,32)
WAX=(173,37,28)
GILT=(224,166,64)
REED=(191,163,109)
PAPER=(248,232,186)
JUTE=(158,137,87)
HIDE=(133,86,57)
INK=(49,36,41)
SEA=(50,99,156)


def drift():
    g=Mesh()
    for j in range(3):
        cx=(-1.013,.0,1.029)[j]
        cz=(-.16,.16,-.205)[j]
        rim=[]
        for i in range(49):
            a=i*pi/24
            span=.695+.065*sin(5*a+j)+.024*sin(11*a)
            x=span*cos(a)
            z=.81*span*sin(a)
            rim.append([[cx+x*w,.009*(1.-w**2)+.00061*j,cz+z*w]for w in (0.,.71,1.06)])
        for i in range(48):
            for k,col in enumerate(((218,227,241),(187,204,225))):
                a,b,c,d=rim[i][k],rim[i][k+1],rim[i+1][k+1],rim[i+1][k]
                if k==0:g.tris("ink",[a,c,b],[0,1,2],[(0,0),(0,1),(1,1)],col)
                else:g.quad("ink",[a,d,c,b],col=col)
    return g


def pack():
    g=Mesh()
    # A split fold across the open mouth leaves a ledge under the document.
    box(g,0.,.031,0.,.218,.062,.17,HIDE)
    for side in (-1,1):
        box(g,.106*side,.075,.029,.019,.074,.115,LEATHER)
        box(g,.097*side,.114,.023,.018,.006,.116,STRAP)
        box(g,.074*side,.031,0.,.016,.066,.176,STRAP)
        box(g,.074*side,.049,-.089,.021,.023,.006,GILT)
        box(g,.074*side,.049,-.094,.014,.013,.005,STRAP)
    box(g,0.,.066,0.,.158,.006,.145,REED)
    box(g,0.,.083,.087,.211,.054,.022,LEATHER)
    box(g,0.,.111,.085,.16,.006,.023,HIDE)
    for i in range(9):
        box(g,.017*(i-4),.107,.071,.007,.002,.004,REED)
    for z in (.108,.203):
        g.tube("ink",(-.097,.091,z),(.097,.091,z),.018,12,LEATHER)
    for i in range(5):
        box(g,0.,.104-i*.006,.118+.018*i,.185,.013,.025,HIDE)
    return g


def sheet(writ):
    g=Mesh()
    box(g,0.,0.,0.,.095,.003,.117,PAPER)
    edge=GILT if writ else SEA
    for x in (-.044,.044):
        box(g,x,.0018,0.,.003,.001,.116,edge)
    for z in (-.054,.054):
        box(g,0.,.0018,z,.085,.001,.0026,edge)
    for i in range(5):
        for j in range(4 if i<3 else 2):
            x=.034-.0165*i
            z=.041-.020*j
            box(g,x,.0025,z,.0025,.0013,.014,INK)
            box(g,x-.003,.0025,z+.002,.009,.0013,.002,INK)
            if ((i+j)%3)!=1:
                box(g,x+.003,.0025,z-.004,.008,.0013,.002,INK)
    if writ:
        g.tube("ink",(-.022,.002,-.033),(-.022,.005,-.033),.014,16,WAX)
        for i in range(8):
            a=i*pi/4
            g.tube("ink",(-.022,.005,-.033),(-.022+.01*cos(a),.005,-.033+.01*sin(a)),.0012,6,GILT)
    else:
        for s in (-1,1):
            g.tube("ink",(-.022,.003,-.041),(-.022+s*.014,.003,-.026),.0021,8,SEA)
            g.tube("ink",(-.022,.003,-.038),(-.022+s*.009,.003,-.031),.0011,6,SEA)
    return g


def rest(parts,f):
    names={b["name"]:b for b in parts}
    sit=smooth(f,26.,87.)
    up=smooth(f,1.,23.)-smooth(f,66.,100.)
    world={};gs={};turn={}
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2360],sit)
        if n in ('head','spine'):
            a=-.12*up if n=='head'else -.071*sit
            k['q']=quaternion((local_matrix(k)@parent)[:3,:3]@matrix(Z,a)@np.linalg.inv(parent[:3,:3]))
        if n.startswith(('thigh','upper')):
            side=n[-1]
            sign=1 if side=='F'else -1
            anchor=(local_matrix(k)@parent)[3,:3]
            if n.startswith('thigh'):
                brace(b,names,anchor,np.array([(1.-sit)*sign*1.15,5.955,sign*(6.12+.42*sit)]),gs,sign*.087)
            else:
                pos=anchor+np.array([8.+6.*sit+4.*up,-26.+25.*up,sign*(4.+3.*up)])
                hands(b,names,anchor,pos,gs)
                turn[side]=orientation([.714,1.61*up-.673,.087*sign],[.28*up,.854*(1.-up),-.93*sign])
        if n in gs:k['q']=quaternion((gs[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith('foot'):
            k['q']=quaternion(b['bind'][:3,:3]@np.linalg.inv(parent[:3,:3]))
        if n.startswith(('hand',)+FINGERS):
            side=n[-1]if n.startswith('hand')else n[-2]
            k['q']=quaternion(b['bind'][:3,:3]@turn[side]@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        yield k


SHAPES={'writ':lambda:sheet(True),'crane':lambda:sheet(False),'leather':pack,'drift':drift}


def files():
    return ['pass_'+k+'.'+ext for k in SHAPES for ext in ('mdl','pm')]+['pass_rest.mot']


def build(root):
    for n,make in SHAPES.items():save(root,'pass_'+n,precise(make()))
    parts=rig("native_chara/town")
    rows=[[] for b in parts]
    for f in range(101):
        for row,key in zip(rows,rest(parts,f)):
            if row and row[-1]['q']@key['q']<0:key['q']=-key['q']
            row.append(key)
    (root/'pass_rest.mot').write_bytes(motion_bytes(parts,rows))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
