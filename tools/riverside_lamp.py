"""A camp reading table, a hand lantern and the private letter from the sash."""
from math import cos,sin,pi
import numpy as np
from court_frames import save,PROJECT
from borders.mesh import Mesh
from payroll_props import box,precise
from sleet_tube import BLACK,TIMBER,GOLD,RED,SCALE,PAPER,MARK,cyl
from kitsuki_hands import X,Y,Z,FINGERS
from phoenix_brush import basis
from ushimo_motion import hands
from valley_hands import rig
from quarry_motion import blend
from drop_soup_motion import local_matrix,quaternion,smooth,matrix
from foe_fidgets import motion_bytes

PARCHMENT=(231,206,152)
ACTOR=np.array([20.518,2.006,10.947])
HEIGHT=2.448
RIG=SCALE*np.array([1.045,1.,1.045])


def table():
    g=Mesh()
    for x in (-.35,.35):
        for z in (-.079,.079):
            box(g,x,.158,z,.035,.316,.032,BLACK)
            box(g,x,.048,z,.039,.015,.036,GOLD)
        box(g,x,.026,0.,.078,.052,.271,TIMBER)
        box(g,x,.289,0.,.103,.049,.241,TIMBER)
    box(g,0.,.121,0.,.699,.019,.045,BLACK)
    box(g,0.,.313,0.,.797,.036,.227,BLACK)
    box(g,0.,.346,0.,.901,.024,.252,TIMBER)
    return g


def letter():
    g=Mesh()
    box(g,0.,0.,0.,.097,.003,.117,PARCHMENT)
    box(g,-.042,.0017,0.,.004,.001,.117,RED)
    for i in range(5):
        for j in range((3,4,3,3,4)[i]):
            x=.039-i*.018;z=.038-j*.019
            box(g,x,.002,z,.003,.001,.013,MARK)
            box(g,x+.001,.002,z+.001,.012,.001,.002,MARK)
    box(g,.024,.0026,-.041,.028,.002,.022,RED)
    box(g,.024,.0036,-.041,.015,.001,.005,PAPER)
    return g


def lantern():
    g=Mesh()
    for x in (-.088,.088):
        for z in (-.087,.087):
            box(g,x,.362,z,.024,.721,.024,BLACK)
    box(g,0.,.08,0.,.227,.032,.23,TIMBER)
    box(g,0.,.341,0.,.244,.031,.244,BLACK)
    box(g,0.,.361,0.,.246,.009,.246,GOLD)
    box(g,0.,.519,0.,.172,.316,.172,(255,205,121))
    box(g,0.,.673,0.,.216,.018,.222,GOLD)
    box(g,0.,.696,0.,.252,.038,.252,BLACK)
    for y in (.399,.512,.640):
        box(g,0.,y,0.,.182,.009,.182,TIMBER)
    cyl(g,0.,.712,0.,.037,.042,TIMBER)
    return g


def paper(f,s):
    u=smooth(f,6.,51.) if s=='F'else smooth(f,64.,109.)
    return np.array([20.518+(.187+.104*u)*(1 if s=='F'else -1),HEIGHT+.0015,10.663])


def wrist(f,s,extra):
    sign=1 if s=='F'else -1
    u=1.-smooth(f,56.,82.) if s=='F'else (1.-smooth(f,113.,139.))if extra else 0.
    rot=basis(False,s,285.)@matrix(Z,-.26*u)
    loc=paper(f,s)-ACTOR
    loc+=np.array([sign*.009,.01604 if s=='F'else .01213,.027])
    dest=np.array([sign*.386,HEIGHT-.006-2.+.0194,-.274])
    loc=u*loc+(1.-u)*dest
    loc[1]+=.031*sin(pi*u)
    root=np.array([-loc[2],loc[1],loc[0]])/RIG
    return root-np.array([.81,-8.05,.149*sign])@rot,rot


def pose(parts,f,extra):
    world={};goals={};dirs={}
    bind={b['name']:b for b in parts}
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][162],b['keys'][162],0.)
        if n in ('spine','head'):
            lift=smooth(f,145.,191.)
            pitch=(-.428+.583*lift)if n=='head'else(-.093+.101*lift)
            swing=(1.-smooth(f,45.,67.))-(smooth(f,51.,74.)-smooth(f,117.,140.)if extra else 0.)
            yaw=-(.328 if n=='head'else .073)*(swing-.941*lift)
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith('foot'):
            mat=b['bind'][:3,:3]@matrix(Z,-1.911)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            a=(local_matrix(k)@parent)[3,:3]
            side=n[-1]
            root,dirs[side]=wrist(f,side,extra)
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
    return ['bank_'+s+'.'+ext for s in ('table','sash','light')for ext in ('mdl','pm')]+['bank_evidence.mot']


def build(root):
    for name,mesh in (('table',table()),('sash',letter()),('light',lantern())):
        save(root,'bank_'+name,precise(mesh))
    parts=rig('native_chara/town')
    rows=[[]for _ in parts]
    for extra in (False,True):
        for f in range(196):
            for tr,k in zip(rows,pose(parts,f,extra)):
                if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
                tr.append(k)
    (root/'bank_evidence.mot').write_bytes(motion_bytes(parts,rows))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
