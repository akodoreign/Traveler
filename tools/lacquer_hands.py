"""Kagehisa's sealed dispatch. Town pose, tabletop coordinates in metres."""
from math import sin,cos,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import save,PROJECT
from payroll_props import box,precise
from sleet_tube import BLACK,LAC,RED,GOLD,TIMBER,WOOD,PAPER,MARK
from kitsuki_hands import X,Y,Z,orientation,FINGERS
from ushimo_motion import hands
from valley_hands import rig
from quarry_motion import blend
from drop_soup_motion import local_matrix,quaternion,smooth,matrix
from foe_fidgets import motion_bytes

SCALE={True:.01125*np.array([1.045,.964,1.045]),False:.01125*np.array([1.005*1.045,.9265,1.035*1.045])}


def order():
    g=Mesh()
    for a,b,r,col in [(-.159,.152,.076,LAC),(-.167,-.146,.078,BLACK),
                      (-.158,-.154,.080,GOLD),(.149,.159,.079,BLACK),(.142,.147,.077,GOLD),
                      (.159,.171,.076,LAC),(.169,.173,.068,RED)]:
        g.tube("ink",(0.,0.,a),(0.,0.,b),r,32,col)
    for i in range(4):
        a=.54+i*.49
        z=-.032+.031*i
        g.tube("ink",(0.,.076*cos(a),z),(-.012,.076*cos(a),z+.009),.006,8,GOLD)
    # Scallops surround the Champion's red face stamp on the cap.
    for i in range(9):
        a=i*pi*2./9.
        x,y=.032*cos(a),.032*sin(a)
        g.tube("ink",(x,y,.172),(x,y,.175),.013,9,GOLD)
        g.tube("ink",(x,y,.174),(x,y,.176),.008,9,RED)
    g.tube("ink",(0.,0.,.172),(0.,0.,.176),.019,16,GOLD)
    g.tube("ink",(0.,0.,.175),(0.,0.,.177),.013,12,MARK)
    return g


def shoji():
    g=Mesh()
    box(g,0.,.924,0.,.022,1.842,.871,PAPER)
    for i in range(15):
        y=.126+i*.119
        box(g,0.,y,0.,.027,.008,.884,TIMBER)
    for i in range(8):
        box(g,0.,.926,(i-3.5)*.116,.03,1.83,.009,TIMBER)
    for i in (-1,1):
        box(g,0.,.924,.443*i,.048,1.846,.027,BLACK)
        box(g,0.,.924,.443*i,.052,1.826,.011,WOOD)
        box(g,0.,.924+.896*i,0.,.042,.056,.867,BLACK)
        box(g,0.,.924+.896*i,0.,.045,.011,.867,GOLD)
        box(g,0.,.921,.409*i,.048,.103,.025,BLACK)
        box(g,0.,.922,.409*i,.052,.079,.014,GOLD)
    box(g,0.,.117,0.,.045,.126,.877,LAC)
    for i in range(-3,4):
        z=i*.113
        g.tube("ink",(-.024,.111,z),(.024,.111,z),.018,10,GOLD)
    return g


def center(f):
    u=smooth(f,0.,43.)
    v=smooth(f,82.,119.)
    w=smooth(f,129.,177.)
    return np.array([.262+.112*u+.106*v,.821+.052*u-.039*v+.078*w,0.])


def wrist(f,host,sign):
    a=orientation([.99,.045,.012],[0.,1.,0.])
    if sign==1:
        mirror=np.diag([1.,1.,-1.])
        a=mirror@a@mirror
    point=center(f)
    if not host:point[0]=.762-point[0]
    point+=np.array([.015,-.1012 if host else -.09965,(.11 if host else .039)*sign])
    rest=np.array([.191,.692,.154*sign])
    t=(1.-smooth(f,68.,82.))if host else smooth(f,43.,68.)
    point=rest+t*(point-rest)
    return point/SCALE[host]-np.array([.81,-7.31,.149*sign])@a,a


def posture(parts,f,host):
    names={b['name']:b for b in parts}
    gs={};world={};points={}
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2186],0.)
        if n in ('spine','head'):
            if host:turn=-.055-.119*(smooth(f,0.,42.)-smooth(f,68.,92.))
            else:turn=-.107-.156*smooth(f,40.,70.)+.145*smooth(f,79.,114.)-.204*smooth(f,130.,177.)
            if n=='spine':turn*=.56
            a=(local_matrix(k)@parent)[:3,:3]@matrix(Z,turn)
            k['q']=quaternion(a@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            side=n[-1]
            origin=(local_matrix(k)@parent)[3,:3]
            points[side]=wrist(f,host,1 if side=='F'else -1)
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


def files():
    return ['office_'+s+'.'+ext for s in ('tube','panel') for ext in ('mdl','pm')]+['office_pass.mot']


def build(root):
    save(root,'office_tube',precise(order()))
    save(root,'office_panel',precise(shoji()))
    parts=rig('native_chara/town')
    rows=[[]for b in parts]
    for i in range(285):
        host=i<105
        f=min(i,99)if host else i-105
        for tr,k in zip(rows,posture(parts,f,host)):
            if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
            tr.append(k)
    (root/'office_pass.mot').write_bytes(motion_bytes(parts,rows))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
