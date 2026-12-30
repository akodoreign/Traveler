"""A white silk fan, rushes, a cedar post and two distant watch fires."""
from math import pi,cos,sin
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import box,precise,plane
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from quarry_motion import blend
from valley_hands import rig
from root_walk import land
from ushimo_motion import hands
from foe_fidgets import motion_bytes
from sleet_tube import TIMBER,BLACK,PAPER,GOLD
from false_wax import CHIEF,SCALE

WHITE=(255,253,239)
SHADE=(222,226,220)
BARK=(94,59,37)
BURN=(242,124,43)
LEAF=(110,124,88)
WOOD=(181,132,80)
RADIUS=.0115
SEAT=.2973
THICK=9.65


def post():
    g=Mesh()
    g.tube("ink",(0.,0.,0.),(0.,SEAT-.013,0.),.143,12,BARK)
    g.tube("ink",(0.,SEAT-.013,0.),(0.,SEAT,0.),.143,12,WOOD)
    for y in (.093,.177,.277):
        g.tube("ink",(0.,y,0.),(0.,y+.022,0.),.147,12,BLACK)
    for y in (.198,.219,.241):
        g.tube("ink",(0.,y,0.),(0.,y+.021,0.),.149,12,WHITE if y!=.219 else SHADE)
    for i in range(5):
        box(g,-.031+.014*i,.217,.15,.006,.036-.003*i,.006,TIMBER)
    return g


def rushes():
    g=Mesh()
    for i in range(49):
        x=.555*sin(i*1.329)
        z=.215*cos(i*2.458)
        y=.412+.491*abs(cos(i*.782))
        bend=.186*cos(i*7.184)
        g.tube("ink",(x,-.014,z),(x+bend,y,z+.065),.008,5,LEAF)
        if i%3==0:g.tube("ink",(x+bend,y,z+.065),(x+bend*1.104,y+.133,z+.072),.017,6,WOOD)
        plane(g,[(x-.016,.0,z),(x+.028,.0,z),(x-bend*.966,.62*y,z+.04)],(147,150,88))
    return g


def fan():
    g=Mesh()
    def node(j,r):
        a=(j-9.)*.115
        return r*sin(a),r*cos(a),.0034 if j%2 else -.0034
    for j in range(18):
        plane(g,[node(j,.074),node(j+1,.074),node(j+1,.239),node(j,.239)],WHITE if j%2 else SHADE)
        plane(g,[node(j,.239),node(j+1,.239),node(j+1,.244),node(j,.244)],GOLD)
    for i in range(19):
        g.tube("ink",(0.,-.006,0.),node(i,.232 if i in (0,18)else .074),.003,5,WOOD)
    g.tube("ink",(0.,-.236,0.),(0.,0.,0.),RADIUS,14,BARK)
    g.tube("ink",(0.,-.241,0.),(0.,-.226,0.),.014,12,GOLD)
    g.tube("ink",(0.,-.002,-.017),(0.,-.002,.017),.017,16,GOLD)
    return g


def hearth():
    g=Mesh()
    for j in range(7):
        a=pi*2*j/7.
        g.tube("ink",(.262*cos(a),-.014,.262*sin(a)),(-.137*cos(a),.299,-.137*sin(a)),.061,6,BARK)
        g.tube("ink",(.262*cos(a),.0,.262*sin(a)),(.226*cos(a),.021,.226*sin(a)),.066,6,WOOD)
    for j in range(11):
        a=pi*2*j/11.
        bottom=(.127*cos(a),.119,.127*sin(a))
        mid=(.168*cos(a),.406,.168*sin(a))
        hi=(.14*cos(a)+.086,.645+.192*cos(j*2.697),.086*sin(a))
        col=BURN if j%3 else (252,213,103)
        g.tube("ink",bottom,mid,.069,6,col)
        g.tube("ink",mid,hi,.044,6,col)
    return g


def ripple():
    g=Mesh()
    for j in range(39):
        if j%7==0:continue
        a=2*pi*j/39.;b=2*pi*(j+1)/39.
        g.tube("ink",(.322*cos(a),0.,.291*sin(a)),(.322*cos(b),0.,.291*sin(b)),.005,5,(184,217,218))
    return g


def centre(f):
    a=smooth(f,5.,48.)
    b=smooth(f,116.,169.)
    return np.array([.086*(1.-a)-.133*b,.995-.025*a+.104*b,-.178])


def wrist(f,host):
    r=orientation([.991,.078,-.04],[-.08,.06,-1.])
    sign=1 if host else -1
    if not host:
        flip=np.diag([1.,1.,-1.])
        r=flip@r@flip
    v=centre(f)
    target=np.array([.367-sign*v[0],v[1]-(.062 if host else .169),.178*sign])
    u=1.-smooth(f,86.,111.)if host else smooth(f,14.,74.)
    if host:target[2]+=.00764
    else:target[2]-=.00583
    target=u*target+(1.-u)*np.array([.163,.724,.224*sign])
    target[2]+=.064*sign*sin(pi*u)
    return target/(CHIEF if host else SCALE*[1.045,1.,1.045])-np.array([.81,-6.63,.149*sign])@r,r


def pose(parts,f,host):
    named={p["name"]:p for p in parts}
    world={};goals={}
    side='F'if host else 'N'
    root,turn=wrist(f,host)
    for b in parts:
        n=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        k=blend(b["keys"][2186],b["keys"][2186],0.)
        if n=="head":
            a=(local_matrix(k)@parent)[:3,:3]@matrix(Z,-.269+.307*smooth(f,97.,139.))@matrix(Y,(1 if host else -1)*.261*(1.-smooth(f,135.,170.)))
            k["q"]=quaternion(a@np.linalg.inv(parent[:3,:3]))
        if n=="upper"+side:hands(b,named,(local_matrix(k)@parent)[3,:3],root,goals)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n=="hand"+side or (n.startswith(FINGERS)and n[-2]==side):
            r=turn
            if n.startswith(FINGERS):
                a=(.254 if n.startswith("thumb")else .544)*int(n[-1])
                r=matrix(X,a if host else -a)@r
            k["q"]=quaternion(b["bind"][:3,:3]@r@np.linalg.inv(parent[:3,:3]))
        world[b["id"]]=local_matrix(k)@parent
        yield k


PARTS={"post":post,"reeds":rushes,"fan":fan,"fire":hearth,"ripple":ripple}


def files():return ['truce_'+k+'.'+x for k in PARTS for x in ('mdl','pm')]+['truce_fan.mot']


def build(root):
    for k,fn in PARTS.items():save(root,'truce_'+k,precise(fn()))
    parts=rig('native_chara/town')
    rows=[[]for _ in parts]
    for j in range(3):
        for f in range(180 if j!=2 else 58):
            motion=pose(parts,f,j==1)if j!=2 else land(parts,1.,yseat=42.38,reach=THICK,phase=f/57.)
            for tr,k in zip(rows,motion):
                if tr and tr[-1]["q"]@k["q"]<0:k["q"]=-k["q"]
                tr.append(k)
    (root/'truce_fan.mot').write_bytes(motion_bytes(parts,rows))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
