"""One intercepted note, the old impression still visible beside the second seal."""
from math import sin,cos,pi
import numpy as np
from court_frames import save,PROJECT
from borders.mesh import Mesh
from payroll_props import box,precise
from sleet_tube import SCALE,cyl,BLACK,PAPER,MARK,RED
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from ushimo_motion import hands
from valley_hands import rig
from quarry_motion import blend
from drop_soup_motion import local_matrix,quaternion,smooth,matrix
from foe_fidgets import motion_bytes

CHIEF=.01125*np.array([.965,.962,.975])
RANGE=.714


def forgery():
    g=Mesh()
    box(g,0.,0.,0.,.242,.003,.183,PAPER)
    box(g,.094,.0018,0.,.005,.0012,.183,(148,112,86))
    for i in range(5):
        x=.071-i*.032
        for j in range((4,5,3,4,4)[i]):
            z=.068-.019*j
            box(g,x,.0021,z,.002,.0012,.013,MARK)
            box(g,x-.001,.0024,z+.003,.011,.0013,.002,MARK)
            box(g,x,.0024,z-.003,.008,.0013,.002,MARK)
    # Dull, uneven residue and torn fibres. The top seal has a different centre.
    for i in range(36):
        t=i*pi/18.
        if i not in (6,10,21,22):
            cyl(g,-.016+.023*cos(t),.0014,-.05+.023*sin(t),.0022+.0005*sin(11*t),.0021,(153,75,51),7)
        if i%3==2:
            x=-.016+.026*cos(t)
            z=-.05+.026*sin(t)
            g.tube("ink",(x,.002,z),(x+.003*cos(t),.0038,z+.006*sin(t)),.0014,5,(175,138,102))
    cyl(g,.006,.0014,-.05,.024,.0044,(121,35,38))
    cyl(g,.006,.00575,-.05,.021,.0027,RED)
    for s in (-1,1):
        for j in range(4):
            g.tube("ink",(.006,.0086,-.053),(.006+s*(.017-.0018*j),.0086,-.043+.002*j),.0011,5,(251,170,120))
    g.tube("ink",(.006,.0086,-.062),(.006,.0086,-.039),.0013,6,(251,170,120))
    return g


def leaf(f):
    u=smooth(f,25.,70.)
    v=smooth(f,137.,183.)
    return np.array([RANGE-.256-.101*u-.095*v,.937-.123*u+.087*v,0.])


def wrist(f,s,host):
    sign=1 if s=='F'else -1
    turn=orientation([.99,.045,.012],[0.,1.,0.])
    if sign==1:
        flip=np.diag([1.,1.,-1.])
        turn=flip@turn@flip
    pos=leaf(f)
    pos[0]=(RANGE-pos[0] if host else pos[0])-.047
    pos[1]-=.02825 if host else .02644
    pos[2]=.087*sign
    t=smooth(f,98.,136.)if host else 1.-smooth(f,32.,89.)
    pos=pos*(1.-t)+np.array([.196,.686,sign*.162])*t
    pos[1]-=.026*sin(t*pi)
    pos/=CHIEF if host else SCALE*np.array([1.045,1.,1.045])
    return pos-np.array([.81,-7.31,.149*sign])@turn,turn


def pose(parts,f,host):
    names={b['name']:b for b in parts}
    gs={};world={};points={}
    look=smooth(f,32.,58.) if host else 1.-smooth(f,80.,135.)
    if not host:look=.496*look+.504*smooth(f,186.,218.)
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2186],0.)
        if n in ('spine','head'):
            pitch=(-.407+.418*look) if n=='head'else -.143+.107*look
            a=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)
            k['q']=quaternion(a@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            side=n[-1]
            origin=(local_matrix(k)@parent)[3,:3]
            points[side]=wrist(f,side,host)
            hands(b,names,origin,points[side][0],gs)
        if n in gs:k['q']=quaternion((gs[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            side=n[-1]if n.startswith('hand')else n[-2]
            rot=points[side][1]
            if n.startswith(FINGERS):
                a=(.082 if n.startswith('thumb')else .063)*int(n[-1])
                rot=matrix(X,a if side=='F'else -a)@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        yield k


def files():return ["twice_sealed.mdl","twice_sealed.pm","twice_sealed.mot"]


def build(root):
    save(root,"twice_sealed",precise(forgery()))
    parts=rig("native_chara/town")
    rows=[[]for _ in parts]
    for host in (False,True):
        for f in range(224):
            for tr,k in zip(rows,pose(parts,f,host)):
                if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
                tr.append(k)
    (root/"twice_sealed.mot").write_bytes(motion_bytes(parts,rows))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
