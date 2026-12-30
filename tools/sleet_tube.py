"""The fractured lacquer seal, the order, the brazier and the roadside offering."""
from math import sin,cos,pi
from pathlib import Path
import numpy as np
from borders.mesh import Mesh
from court_frames import save,PROJECT
from payroll_props import box,precise
from kitsuki_hands import X,Y,Z,orientation,FINGERS
from ushimo_motion import hands
from valley_hands import rig
from post_rise import brace
from quarry_motion import blend
from drop_soup_motion import local_matrix,quaternion,smooth,matrix
from foe_fidgets import motion_bytes

BLACK=(48,27,24)
LAC=(103,30,27)
GOLD=(221,159,67)
RED=(200,50,32)
IRON=(66,54,50)
TIMBER=(135,75,41)
WOOD=(175,112,61)
PAPER=(239,216,169)
MARK=(53,33,32)
STONE=(123,129,148)
ICE=(226,234,243)
CLOUD=(170,198,222)
SCALE=.01125*np.array([1.005,.9265,1.035])
IJAKO=.01125*np.array([1.015,.963,1.015])


def cyl(g,x,y,z,rad,height,c,n=20):
    g.tube("ink",(x,y,z),(x,y+height,z),rad,n,c)


def hearth():
    g=Mesh()
    for z in (-.105,.105):
        for x in (-.425,.425):
            box(g,x,.316,z,.049,.632,.052,BLACK)
            box(g,x,.32,z,.053,.026,.055,GOLD)
    box(g,0.,.593,0.,.874,.048,.228,TIMBER)
    box(g,0.,.63,0.,.966,.036,.335,BLACK)
    box(g,0.,.65,0.,.974,.004,.341,GOLD)
    box(g,0.,.661,0.,.98,.018,.345,WOOD)
    for i in range(3):
        a=i*2*pi/3
        cyl(g,-.665+.128*cos(a),0.,.128*sin(a),.024,.48,IRON)
    for r,y,h,col in [(.16,.45,.077,IRON),(.18,.52,.098,BLACK),(.185,.592,.015,GOLD),
                      (.195,.615,.046,IRON),(.172,.657,.012,BLACK)]:
        cyl(g,-.665,y,0.,r,h,col,24)
    for i in range(25):
        a=i*2.401
        r=.143*(i/25)**.5
        cyl(g,-.665+cos(a)*r,.667,sin(a)*r,.027,.011+(i%5)*.004,[(245,122,48),(96,48,38),(186,54,25)][i%3],6)
    # The paper rests on the tapered lip inside the tube.
    for i in range(2):
        x=-.342+.153*i
        box(g,x,.683,0.,.045,.026,.166,TIMBER)
        for z in (-.07,.07):box(g,x,.704,z,.045,.053,.031,TIMBER)
    axis=(-.413,-.102)
    for a,b,r,col in [(axis[0],axis[1],.076,LAC),(-.421,-.400,.078,BLACK),
                      (-.412,-.409,.080,GOLD),(-.112,-.102,.079,BLACK),(-.119,-.114,.077,GOLD)]:
        g.tube("ink",(a,.773,0.),(b,.773,0.),r,32,col,caps=False)
    g.tube("ink",(-.421,.773,0.),(-.41,.773,0.),.078,32,BLACK)
    g.tube("ink",(-.102,.773,0.),(-.411,.773,0.),.073,32,BLACK,caps=False)
    for i in range(4):
        x=-.222+.031*i
        a=.54+i*.49
        g.tube("ink",(x,.773+.076*cos(a),.076*sin(a)),(x+.009,.773+.076*cos(a),.076*sin(a)),.006,8,GOLD)
    return g


def spark():
    g=Mesh()
    for i in range(9):
        a=i*2.401
        x=(i/9)**.5*.126*sin(a)
        z=(i/9)**.5*.126*cos(a)
        for j in range(3):
            cyl(g,x-j*.004,j*.024,z,.024-j*.008,.041+.004*(i%4),[(236,88,21),(255,177,48),(255,224,129)][j],6)
    return g


def broken(sign):
    # Each side of the split has the same slightly jagged edge.
    g=Mesh()
    for i in range(16):
        z=(i-7.5)*.0096
        span=(.077**2-z*z)**.5
        split=(1+(i*3)%5)*.002-.006
        top=sign*span
        box(g,0.,z,(top+split)*.5,.013,.00961,abs(top-split),LAC)
        if 5<=i<=10:
            box(g,.007,z,(split+sign*.028)*.5,.006,.00963,abs(sign*.028-split),RED)
        box(g,.007,z,top*.89,.003,.0096,.006,GOLD)
    return g


def note():
    g=Mesh()
    box(g,0.,0.,0.,.199,.003,.117,PAPER)
    box(g,.092,.0016,0.,.011,.002,.117,(206,173,128))
    for i in range(3):
        x=.046-i*.043
        for j in range((3,4,3)[i]):
            z=.039-j*.023
            box(g,x,.002,z,.003,.0015,.017,MARK)
            box(g,x-.003,.002,z+.003,.014,.0015,.004,MARK)
            box(g,x+.004,.002,z-.004,.016,.0015,.003,MARK)
    box(g,-.075,.002,-.026,.018,.0015,.018,RED)
    return g


def offerings():
    g=Mesh()
    box(g,0.,.103,0.,.799,.206,.311,STONE)
    box(g,0.,.218,0.,.892,.024,.389,CLOUD)
    box(g,0.,.251,0.,.866,.042,.376,STONE)
    for i in range(3):
        x=(i-1)*.236
        cyl(g,x,.272,0.,.045,.021,IRON)
        cyl(g,x,.29,0.,.073,.058,TIMBER)
        cyl(g,x,.338,0.,.080,.028,GOLD)
        cyl(g,x,.364,0.,.072,.002,CLOUD)
        for j in range(6):
            a=2*pi*j/6
            cyl(g,x+.073*cos(a),.366,.073*sin(a),.006,.004,ICE,6)
    return g


DESIGNS={"hearth":hearth,"spark":spark,"lid":lambda:broken(1),"cap":lambda:broken(-1),
         "note":note,"water":offerings}


def files():
    return ['sleet_'+s+'.'+ext for s in DESIGNS for ext in ('mdl','pm')]+['sleet_read.mot','sleet_kneel.mot']


def build(root):
    for n,make in DESIGNS.items():save(root,'sleet_'+n,precise(make()))
    parts=rig('native_chara/town')
    for label in ('read','kneel'):
        rows=[[] for b in parts]
        for f in range(143):
            for tr,key in zip(rows,stance(parts,f,label=='kneel')):
                if tr and tr[-1]['q']@key['q']<0:key['q']=-key['q']
                tr.append(key)
        (root/f'sleet_{label}.mot').write_bytes(motion_bytes(parts,rows))


def paper(f):
    # Relative to the messenger, looking north. The visible edge is taken
    # first, the far edge only once it clears the red cap.
    out=smooth(f,24.,55.)
    lift=smooth(f,68.,109.)
    turn=smooth(f,111.,140.)
    return np.array([.337-.079*lift,.773+.137*lift-.011*turn,
                     .083-.197*out+.114*lift])


def wrist(f,s):
    sign=1 if s=='F'else -1
    turn=orientation([.99,.045,.012],[0.,1.,0.])
    if sign==1:
        flip=np.diag([1.,1.,-1.])
        turn=flip@turn@flip
    start=np.array([.205,.710,.153*sign])
    point=paper(f)+np.array([-.011,-.02644,sign*.072])
    if sign==1:
        # The free hand stays clear of the broken cap.
        u=smooth(f,51.,68.)
        point=start+u*(point-start)
        point[1]+=.089*sin(pi*u)
    else:
        u=smooth(f,0.,24.)
        point=start+u*(point-start)
    point/=SCALE*np.array([1.045,1.,1.045])
    return point-np.array([.81,-7.31,.149*sign])@turn,turn


def lift(f):
    t=smooth(f,32,72)
    return np.array([.471*t,6.72*t,0.])


def maskhand(f,s,frame):
    head=frame[3,:3]
    sign=1 if s=='F'else -1
    turn=orientation([.33,.964,.08],[-.12,.0,1.])
    if sign==1:
        flip=np.diag([1.,1.,-1.])
        turn=flip@turn@flip
    basis=np.stack([frame[2,:3],frame[1,:3],frame[0,:3]])
    turn=turn@basis
    point=head[:3]+np.array([4.082,8.556,sign*5.975])@basis+lift(f)
    point-=np.array([.81,-7.31,.149*sign])@turn
    start=head[:3]+np.array([11.,-25.,sign*14.5])
    u=smooth(f,0.,32.)
    return start+(point-start)*u,turn


def stance(parts,f,kneel):
    names={b['name']:b for b in parts}
    gs={};world={}
    sit=smooth(f,78.,135.) if kneel else 0.
    points={}
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2360],sit)
        if n in ('spine','head'):
            if kneel:
                turn=-.038*float(n=='head')-.021*smooth(f,110.,141.)
            else:
                turn=(-.356+.156*smooth(f,64.,114.)) if n=='head'else -.231+.179*smooth(f,64.,114.)
            a=(local_matrix(k)@parent)[:3,:3]@matrix(Z,turn)
            k['q']=quaternion(a@np.linalg.inv(parent[:3,:3]))
        if kneel and n.startswith('thigh'):
            side=n[-1]
            origin=(local_matrix(k)@parent)[3,:3]
            sign=1 if side=='F'else -1
            brace(b,names,origin,np.array([(1.-sit)*sign*1.15,5.955,sign*(6.12+.42*sit)]),gs,sign*.062)
        if n.startswith('upper'):
            side=n[-1]
            origin=(local_matrix(k)@parent)[3,:3]
            points[side]=maskhand(f,side,world[names['head']['id']]) if kneel else wrist(f,side)
            hands(b,names,origin,points[side][0],gs)
        if n in gs:k['q']=quaternion((gs[n]@np.linalg.inv(parent))[:3,:3])
        if kneel and n.startswith('foot'):
            k['q']=quaternion(b['bind'][:3,:3]@np.linalg.inv(parent[:3,:3]))
        if n.startswith(('hand',)+FINGERS):
            side=n[-1]if n.startswith('hand')else n[-2]
            rot=points[side][1]
            if n.startswith(FINGERS):
                a=(.082 if n.startswith('thumb')else .063)*int(n[-1])
                rot=matrix(X,a if side=='F'else -a)@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        yield k


if __name__=='__main__':build(PROJECT/'resource/native_environment')
