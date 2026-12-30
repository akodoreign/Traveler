"""Treaty copies, the stamped crate lid, and the magistrate's litter."""
from math import sin,cos,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import box,precise,plane
from truce_sign import WHITE,SHADE,BLACK,GOLD,BARK,TIMBER,WOOD,rig,blend,hands
from false_wax import CHIEF,X,Y,Z,FINGERS,orientation
from drop_soup_motion import local_matrix,quaternion,matrix,smooth
from foe_fidgets import motion_bytes
from root_walk import legs

CYAN=(47,116,152)
RED=(156,53,33)
ROSE=(142,66,89)
ASH=(62,53,46)
LID=.184
SCALES=[CHIEF,.01125*np.array([.955,1.022,.955]),.01125*np.array([.955,.9715,.955])]


def letter(c):
    g=Mesh()
    box(g,0.,0.,0.,.221,.003,.194,WHITE)
    box(g,.101,.0018,0.,.007,.001,.182,c)
    for i in range(6):
        for j in range(3+i%4):
            box(g,.069-.024*i,.0027,.056-.018*j,.009,.001,.004,BLACK)
    box(g,-.072,.003,-.061,.026,.003,.026,RED)
    box(g,-.072,.0049,-.061,.018,.001,.018,GOLD)
    return g


def lid():
    g=Mesh()
    for j in range(4):
        y=.086*(j-1.5)
        box(g,0.,y,0.,.363,.085,.016,(WOOD,TIMBER,WOOD,WOOD)[j])
        box(g,-.128,y,.009,.105,.084,.003,ASH)
        for i in range(5):
            box(g,-.064+.006*sin(3*i+7*j),y+.013*(i-2),.009,.048+.034*cos(i+9*j),.014,.003,ASH)
    for x in (-.139,.139):
        box(g,x,0.,-.016,.044,.34,.016,BARK)
        for y in (-.126,.126):box(g,x,y,.009,.011,.011,.003,BLACK)
    for a in range(12):
        def p(k):return (.063+.048*cos(pi*k/6),.021+.048*sin(pi*k/6),.01)
        g.tube("ink",p(a),p(a+1),.006,6,RED)
    for i in (-1,0,1):box(g,.064+i*.017,.027,.01,.008,.033-.011*abs(i),.004,RED)
    return g


def palanquin():
    g=Mesh()
    for s in (-1,1):
        box(g,0.,.036,s*.28,1.091,.072,.067,BARK)
        g.tube("ink",(-1.411,.169,.31*s),(1.411,.169,.31*s),.038,10,TIMBER)
        for x in (-.51,.51):
            box(g,x,.604,.31*s,.065,1.031,.066,BARK)
            box(g,x,.312,.31*s,.071,.047,.072,GOLD)
        box(g,0.,.657,.332*s,.952,.814,.023,ROSE)
        for j in range(-6,7):
            box(g,j*.072,.731,.348*s,.046,.634,.016,(184,91,99))
        box(g,0.,.422,.35*s,1.01,.025,.017,GOLD)
        box(g,.518*s,.619,0.,.051,.905,.607,TIMBER)
        box(g,.548*s,.713,0.,.022,.487,.44,ROSE)
    box(g,0.,.159,0.,1.14,.187,.766,BLACK)
    for j in range(6):
        box(g,0.,1.091+.035*j,0.,1.324-.082*j,.041,.882-.079*j,BLACK if j!=2 else GOLD)
    return g


def read(parts,j,f):
    scale=SCALES[j]
    world={};targets={}
    named={p["name"]:p for p in parts}
    for b in parts:
        n=b["name"];p=world.get(b["parent"],np.eye(4))
        k=blend(b["keys"][2186],b["keys"][2186],0.)
        if n=="head":
            h=(local_matrix(k)@p)[:3,:3]@matrix(Z,-.374+.437*smooth(f,16.,52.))
            k["q"]=quaternion(h@np.linalg.inv(p[:3,:3]))
        if n.startswith('upper'):
            side=n[-1]
            sign=1 if side=='F'else -1
            r=orientation([.99,.045,.012],[0.,1.,0.])
            if sign>0:
                flip=np.diag([1.,1.,-1.])
                r=flip@r@flip
            targets[side]=r
            pos=np.array([.209,.937-(.02825 if not j else .02954),sign*.087])/scale-np.array([.81,-7.31,.149*sign])@r
            hands(b,named,(local_matrix(k)@p)[3,:3],pos,targets)
        if n in targets:k["q"]=quaternion((targets[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            side=n[-1]if n.startswith("hand")else n[-2]
            r=targets[side]
            if n.startswith(FINGERS):
                a=(.082 if n.startswith("thumb")else .063)*int(n[-1])
                r=matrix(X,a if side=='F'else -a)@r
            k["q"]=quaternion(b["bind"][:3,:3]@r@np.linalg.inv(p[:3,:3]))
        world[b["id"]]=local_matrix(k)@p
        yield k


def carry(parts,f):
    names={b['name']:b for b in parts}
    world={};targets={}
    scale=SCALES[2]
    s=min(10.,f/8.)
    v=smooth(f,72.,93.)
    for b in parts:
        n=b["name"];p=world.get(b["parent"],np.eye(4))
        k=blend(b["keys"][2186],b["keys"][2186],0.)
        if n in ("pelvis","sheathed"):k["p"]=np.array([0.,52.47+3.293*sin(pi*s)**2,-.744*sin(pi*s)])
        if n.startswith("thigh"):
            sign=1. if n.endswith("F")else -1.
            a=min(10,int(s));a+=int((a%2==0)!=(sign>0))
            start=min(9,max(0,a-1));end=min(9,a+1)
            u=smooth(s-a,0.,1.)
            step=s*s*.5 if s<1. else 9.-(10.-s)**2*.5 if s>9. else s-.5
            pos=[(start+(end-start)*u-step)*.404/scale[0],6.073+10.64*sin(pi*max(0.,s-a))**2,sign*6.953]
            legs(b,names,(local_matrix(k)@p)[3,:3],np.array(pos),targets,sign,0.)
        if n=="upperF":
            h=(local_matrix(k)@p)[:3,:3]@matrix(Z,.605*sin(pi*s))
            k["q"]=quaternion(h@np.linalg.inv(p[:3,:3]))
        if n=="upperN":
            origin=(local_matrix(k)@p)[3,:3]
            target=np.array([.207,.742+.012*v,-.219])/scale
            hands(b,names,origin,target,targets)
        if n=="head":
            h=(local_matrix(k)@p)[:3,:3]@matrix(Z,-.279+.314*v)
            k["q"]=quaternion(h@np.linalg.inv(p[:3,:3]))
        if n in targets:k["q"]=quaternion((targets[n]@np.linalg.inv(p))[:3,:3])
        world[b["id"]]=local_matrix(k)@p
        yield k


PIECES={'lion':lambda:letter(GOLD),'crane':lambda:letter(CYAN),'lid':lid,'chair':palanquin}


def files():return ['truce_'+k+'.'+e for k in PIECES for e in ('mdl','pm')]+['truce_hold.mot']


def build(root):
    for k,fn in PIECES.items():save(root,'truce_'+k,precise(fn()))
    parts=rig("native_chara/town")
    rows=[[]for _ in parts]
    for j in range(3):
        for f in range(101 if j==2 else 60):
            take=carry(parts,f)if j==2 else read(parts,j,f)
            for tr,k in zip(rows,take):
                if tr and tr[-1]["q"]@k["q"]<0:k["q"]=-k["q"]
                tr.append(k)
    (root/"truce_hold.mot").write_bytes(motion_bytes(parts,rows))


if __name__=="__main__":build(PROJECT/"resource/native_environment")
