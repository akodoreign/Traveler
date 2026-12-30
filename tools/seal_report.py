"""A raised reading board and the two sweeps across the three pieces of evidence."""
from math import sin,pi
import numpy as np
from court_frames import save,PROJECT
from borders.mesh import Mesh
from payroll_props import box,precise
from sleet_tube import BLACK,LAC,GOLD,PAPER,MARK,TIMBER
from kitsuki_hands import X,Y,Z,FINGERS
from phoenix_brush import basis
from ushimo_motion import hands
from valley_hands import rig
from quarry_motion import blend
from drop_soup_motion import local_matrix,quaternion,smooth,matrix
from foe_fidgets import motion_bytes

SCALE=.01125*np.array([1.036,1.066,1.036])
ACTOR=np.array([13.,5.05975,11.57])
Y0=5.587


def board():
    g=Mesh()
    for x in (-.406,.406):
        for z in (-.083,.083):
            box(g,x,.035,z,.049,.070,.033,BLACK)
            box(g,x,.033,z,.051,.008,.034,GOLD)
    box(g,0.,.071,0.,.892,.017,.236,LAC)
    box(g,0.,.080,0.,.894,.002,.237,GOLD)
    box(g,0.,.0855,0.,.901,.009,.242,TIMBER)
    for x in (-.442,.442):
        box(g,x,.092,0.,.01,.006,.239,BLACK)
    return g


def imperial():
    g=Mesh()
    edge=(152,72,45)
    for k in range(3):
        x=k*.004;z=-k*.004
        box(g,x,k*.0019-.00055,z,.095,.0019,.117,PAPER)
    for i in range(4):
        for j in range(6-i):
            x=.034-i*.021
            z=.034-j*.017
            box(g,x,.00472,z,.003,.001,.013,MARK)
            box(g,x-.001,.00472,z-.002,.012,.001,.002,MARK)
    box(g,-.021,.0052,-.040,.027,.0018,.021,edge)
    for z in (-.043,-.037):
        box(g,-.021,.0065,z,.019,.001,.003,PAPER)
    return g


def paper(f,s):
    phase=smooth(f,4.,48.)
    rise=1.-smooth(f,25.,47.)
    return np.array([13.+(.073+.105*phase)*(1. if s=='F'else -1.),Y0+.0015+.0075*rise,11.268])


def wrist(f,s):
    t=smooth(f,48.,68.)
    rot=basis(False,s,285.)@matrix(Z,-.26*(1.-t))
    sign=1. if s=='F'else -1.
    target=paper(f,s)-ACTOR
    target+=np.array([sign*.026,.01825 if s=='F'else .01545,.026])
    target+=np.array([sign*.115*t,.025*sin(t*pi)+(.00365 if s=='F'else .00655)*t,.007*t])
    root=np.array([-target[2],target[1],target[0]])/SCALE
    return root-np.array([.81,-8.05,.149*sign])@rot,rot


def gaze(f):
    scan=0.
    for i in (65.,133.):
        scan+=smooth(f,i,i+10.)+smooth(f,i+20.,i+35.)-2.*smooth(f,i+49.,i+64.)
    scan-=smooth(f,39.,60.)
    return scan+.51*smooth(f,188.,220.)


def pose(parts,f):
    world={};goals={};dirs={}
    bind={b['name']:b for b in parts}
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][162],b['keys'][162],0.)
        if n in ('spine','head'):
            lift=smooth(f,199.,230.)
            pitch=(-.442+.626*lift)if n=='head'else(-.052+.086*lift)
            yaw=gaze(f)*(.344 if n=='head'else .053)
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith('foot'):
            mat=b['bind'][:3,:3]@matrix(Z,-1.911)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            a=(local_matrix(k)@parent)[3,:3]
            side=n[-1]
            root,dirs[side]=wrist(f,side)
            hands(b,bind,a,root,goals)
            arm=goals['fore'+side]
            arm[:3,:3]=arm[:3,:3]@matrix(root-arm[3,:3],-.98 if side=='N'else .91)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            s=n[-1]if n.startswith('hand')else n[-2]
            r=dirs[s]
            if n.startswith(FINGERS):
                curl=.092 if n.startswith(('ring','little'))else .067 if n.startswith('thumb')else .048
                r=matrix(X,(-1. if s=='N'else 1.)*curl*int(n[-1]))@r
            k['q']=quaternion(b['bind'][:3,:3]@r@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        yield k


def files():
    return ['report_'+s+'.'+ext for s in ('writing','letters')for ext in ('mdl','pm')]+['report_twice.mot']


def build(root):
    save(root,'report_writing',precise(board()))
    save(root,'report_letters',precise(imperial()))
    parts=rig('native_chara/town')
    rows=[[]for _ in parts]
    for f in range(235):
        for tr,k in zip(rows,pose(parts,f)):
            if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
            tr.append(k)
    (root/'report_twice.mot').write_bytes(motion_bytes(parts,rows))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
