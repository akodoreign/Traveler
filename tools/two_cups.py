"""A hand axe, two halves of the same log, and two old cups."""
from math import sin,cos,pi
import numpy as np
import quest_grip as grip
from borders.mesh import Mesh
from court_frames import save,PROJECT
from payroll_props import box,precise
from sleet_tube import cyl,note
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from ushimo_motion import hands
from valley_hands import rig
from quarry_motion import blend
from drop_soup_motion import matrix,quaternion,local_matrix,smooth
from foe_fidgets import motion_bytes

SCALE=.01125*np.array([.96,.922,.96])
BARK=(107,65,50)
RING=(169,118,69)
WOOD=(224,172,95)
ROD=(150,87,47)
HEMP=(94,49,37)
IRON=(60,57,66)
STEEL=(146,153,172)
EDGE=(217,228,234)
TEA=(143,77,28)
RUST=(158,74,51)
GLAZE=(59,121,126)
LIP=(175,203,195)


def axe():
    g=Mesh()
    g.tube("ink",(-.172,0.,0.),(.455,0.,0.),.016,14,ROD)
    for i in range(3):
        x=i*.028-.129
        g.tube("ink",(x-.004,0.,0.),(x+.004,0.,0.),.0175,14,HEMP)
    box(g,.424,0.,0.,.073,.135,.052,IRON)
    box(g,.425,.067,0.,.079,.024,.057,STEEL)
    for j in range(5):
        width=.074+j*.017
        box(g,.428,-.066-.017*j,0.,width,.018,.047-j*.009,[IRON,IRON,STEEL,STEEL,EDGE][j])
    return g


def base():
    g=Mesh()
    cyl(g,0.,0.,0.,.213,.212,BARK)
    cyl(g,0.,.212,0.,.192,.006,RING)
    cyl(g,0.,.218,0.,.165,.003,WOOD)
    for i in range(14):
        x,z=cos(i*pi/7),sin(i*pi/7)
        cyl(g,.201*x,0.,.201*z,.019,.152+.015*(i%3),HEMP if i%2 else RING,6)
    for i in range(5):
        g.tube("ink",(-.21,.054,.45+.11*i),(.213,.054,.45+.11*i),.054,10,BARK)
        g.tube("ink",(-.211,.054,.45+.11*i),(.214,.054,.45+.11*i),.047,10,WOOD)
    for i in range(2):
        g.tube("ink",(-.175,.145,.507+.109*i),(.238,.145,.507+.109*i),.051,10,ROD)
        g.tube("ink",(-.176,.145,.507+.109*i),(.239,.145,.507+.109*i),.044,10,WOOD)
    return g


def half(sign):
    g=Mesh()
    # Both halves meet along the X axis. Long grain follows the cut.
    for i in range(16):
        x=(i-7.5)*.012
        far=sign*(.096**2-x**2)**.5
        box(g,x,.13,far*.5,.012,.26,abs(far),RING if i%4==0 else WOOD)
        box(g,x,.129,far-sign*.005,.012,.258,.0095,BARK if i%2 else HEMP)
    return g


def cup(g,x,z,hue,j):
    cyl(g,x,.496,z,.039,.012,BARK)
    cyl(g,x,.506,z,.053,.041,hue)
    for i in range(24):
        a=pi*i/12
        v=-.008 if i==j else -.004 if abs(i-j)==1 else 0.
        cyl(g,x+.053*sin(a),.52,z+.053*cos(a),.008,.038+v,LIP if v==0 else RING,7)


def table():
    g=Mesh()
    for x in (-.174,.174):
        for z in (-.251,.251):
            box(g,x,.233,z,.05,.466,.064,HEMP)
    box(g,0.,.470,0.,.441,.045,.688,BARK)
    box(g,0.,.494,0.,.436,.004,.681,RING)
    cup(g,.012,-.116,RUST,18)
    cup(g,.012,.116,GLAZE,15)
    return g


def kettle():
    g=Mesh()
    cyl(g,0.,-.061,0.,.061,.122,GLAZE)
    cyl(g,0.,.056,0.,.065,.014,IRON)
    cyl(g,0.,.069,0.,.018,.018,GLAZE)
    g.tube("ink",(.04,.001,0.),(.157,.07,0.),.016,10,LIP)
    g.tube("ink",(.156,.069,0.),(.176,.083,0.),.012,12,IRON)
    for j in (-1.,1.):
        g.tube("ink",(0.,.019,j*.058),(.0,.132,j*.061),.009,9,ROD)
    g.tube("ink",(0.,.132,-.073),(0.,.132,.073),.01,10,ROD)
    return g


def pour():
    g=Mesh()
    cyl(g,0.,-.137,0.,.004,.139,TEA,8)
    return g


def drink():
    g=Mesh()
    cyl(g,0.,-.002,0.,.048,.004,TEA)
    return g


def demand():
    g=note()
    box(g,-.066,.002,.024,.024,.002,.041,HEMP)
    box(g,-.066,.004,.024,.018,.002,.035,WOOD)
    return g


def cut(f):
    u=smooth(f,0.,36.)
    v=smooth(f,44.,64.)
    w=smooth(f,62.,70.)
    dist=.223-.122*u+.129*v
    return np.array([dist,.817+.307*u-.337*v-.123*w,0.]),.45+1.26*u-2.11*v


def pour_at(f):
    a=smooth(f,181.,203.)-smooth(f,224.,242.)
    b=smooth(f,260.,278.)-smooth(f,301.,319.)
    u=smooth(f,236.,265.)
    return np.array([.18,.728+.022*(1.-a-b),-.116+.232*u]),-.707*(a+b)


def tilt(v,s):
    return np.array([cos(v),sin(v),s])


def wrist(f,side):
    sign=1 if side=='F'else -1
    left=sign==1
    if f<110:
        center,a=cut(f)
        target=center+tilt(a,0.)*(.034*sign-.068)
        follow=smooth(f,42.,53.)*(1.-smooth(f,54.,65.))
        sweep=.89+.48*follow-.28*smooth(f,54.,68.)
        reach=tilt(a-pi*.5,0.)@matrix(tilt(a,0.),sign*(sweep+.448))
        return grip.handle(target,tilt(a,0.),SCALE,side,.016,reach)
    elif f<180:
        cycle=sin((f-125)*pi/11)*smooth(f,123,132)*(1.-smooth(f,162,179))
        point=np.array([.286,.849+.012*cycle,.072*sign])+[-.011,-.02693,0.]
        turn=orientation([.99,.045,.012],[0.,1.,0.])
        if left:
            flip=np.diag([1.,1.,-1.]);turn=flip@turn@flip
    else:
        center,a=pour_at(f)
        target=center+.132*tilt(a+pi*.5,0.)+.029*sign*Z
        return grip.handle(target,-sign*Z,SCALE,side,.01,tilt(.46+.48*a,0.))
    return point/SCALE-np.array([.81,-7.31,.149*sign])@turn,turn


def pose(parts,f):
    names={b["name"]:b for b in parts}
    world={};gs={}
    targets={side:wrist(f,side)for side in 'NF'}
    for b in parts:
        n=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2186],0.)
        if n in ('head','spine'):
            head=n=='head'
            if f<110:pitch=(-.246 if head else -.134)+.216*smooth(f,0.,36.)-.293*smooth(f,44.,68.)
            elif f<180:
                pulse=smooth(f,121.,137.)*(1.-smooth(f,158.,179.))
                pitch=(-.342 if head else -.147)+pulse*((.614 if head else .283)+.113*sin((f-125)*pi/6))
            else:pitch=-.325 if head else -.133
            k['q']=quaternion((local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            anchor=(local_matrix(k)@parent)[3,:3]
            hands(b,names,anchor,targets[n[-1]][0],gs)
        if n in gs:k['q']=quaternion((gs[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            side=n[-1] if n.startswith('hand')else n[-2]
            rot=targets[side][1]
            if len(targets[side])==3:
                rot=grip.finger_turn(n,rot,targets[side][2],1.)
            elif n.startswith(FINGERS):
                angle=.077*int(n[-1])
                rot=matrix(X,angle if side=='F'else -angle)@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        yield k


MESH={'axe':axe,'stump':base,'left':lambda:half(-1),'right':lambda:half(1),'table':table,
      'kettle':kettle,'pour':pour,'drink':drink,'note':note,'demand':demand}


def files():
    return ['mountain_'+n+'.'+ex for n in MESH for ex in ('mdl','pm')]+['mountain_tea.mot']


def build(root):
    for n,draw in MESH.items():save(root,'mountain_'+n,precise(draw()))
    (root/'mountain_tea.mot').write_bytes(motion())


def motion():
    parts=rig('native_chara/town')
    rows=[[]for b in parts]
    for f in range(321):
        for row,k in zip(rows,pose(parts,f)):
            if row and row[-1]['q']@k['q']<0:k['q']=-k['q']
            row.append(k)
    return motion_bytes(parts,rows)


if __name__=='__main__':build(PROJECT/'resource/native_environment')
