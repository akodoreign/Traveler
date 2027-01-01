"""On the west pier and across the sloping plank to the Crane junk."""
from functools import lru_cache
from math import atan,cos,floor,pi,sin
from pathlib import Path
import sys
import numpy as np

from borrowed_body_assets import bank
from camp_shadows_assets import rig
from chapel_cry_assets import hands
from drop_soup_motion import matrix,quaternion,local_matrix,smooth
from human_fit import mesh
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from root_walk import legs

SCALE=.01125*np.array([[.943,.963,.943],[.970*1.045,1.0106,.99*1.045]])
PLANK=(6.2900390625,8.18994140625)
TOP,DECK=2.581298828125,2.013427734375
NAME="native_environment/sanae_gangway"
STRIDE=.204
START=5.832
WALK=109
N=298


def floor_y(z):
    return DECK+(TOP-DECK)*np.clip((PLANK[1]-z)/(PLANK[1]-PLANK[0]),0.,1.)


@lru_cache(None)
def soles(man,s):
    m=mesh("native_tailoring/"+("L_rensei" if man else "L_furisode"))[0]
    k="footF" if s>0 else "footN"
    keep=(m.points[:,1]<1.35)&(m.weights()[:,m.bones.index(k)]>.99)
    return m.points[keep]-rig()[1][k]["bind"][3,:3]


def travel(t):
    # Meet the middle of the two supports, easing in from parallel feet.
    return t-.5+.5*max(0.,1.-t)**2-.5*max(0.,t-16.)**2


def along(t,man):
    return START+.147*man+STRIDE*travel(t)


def foot(man,s,t):
    # The rear foot starts and ends beside the other. Its ankle remains
    # fixed above a single place on the plank until its next step.
    k=min(16,int(t))
    u=t-k
    flying=s==(-1 if k%2==0 else 1)
    step=k
    if flying:
        lo=max(0,k-1)
        hi=min(16,k+1)
        step=lo+(hi-lo)*smooth(u,.03,.97)
    z=START+.147*man+STRIDE*step
    ramp=PLANK[0]<z<PLANK[1]
    pitch=-atan((TOP-DECK)/(PLANK[1]-PLANK[0])*SCALE[man,0]/SCALE[man,1]) if ramp else 0.
    if flying:pitch+=.082*sin(2.*pi*u)*sin(pi*u)
    rot=matrix(Z,pitch)
    shoe=soles(man,s)@rot*SCALE[man]
    support=max(floor_y(z+shoe[:,0])-shoe[:,1])-floor_y(along(t,man))
    lift=.078*sin(pi*u)**2 if flying else 0.
    return np.array([(step-travel(t))*STRIDE,support+lift+.00046,s*(.067 if man else .059)]),rot


def pose(man,f):
    parts,named=rig()
    scale=SCALE[man]
    walk=f>=WALK
    t=min(17.,max(0.,(f-WALK)/10.))
    bow=smooth(f,1.,23.)-smooth(f,28.,52.)
    nod=smooth(f,16.,33.)-smooth(f,34.,51.)
    raise_fan=smooth(f,51.,76.)-smooth(f,81.,106.)
    change=smooth(f,WALK+157.,N-1.)
    move=smooth(t,0.,1.)-smooth(t,16.,17.)
    rock=move*cos(pi*t)
    sway=move*sin(pi*t)
    wait=sin(f*pi/36.)*(1.-move)
    feet=[foot(man,s,t) for s in (-1,1)]
    base=60.215-.384*man-.418*move-.163*bow
    hip=np.array([.005*rock,base*scale[1],.012*rock])
    for j,(plant,_) in enumerate(feet):
        x,y,z=(plant-hip)/scale
        hip[1]=min(hip[1],plant[1]+scale[1]*(2.+max(0.,51.89**2-x*x-(z-(j*2-1)*5.5)**2)**.5))
    world,goals={},{}
    for b in parts:
        n=b["name"]
        key=dict(b["keys"][2186])
        p=world.get(b["parent"],np.eye(4))
        s=1 if n.endswith("F") else -1
        if n in ("pelvis","sheathed"):key["p"]=hip/scale
        if n.startswith("thigh"):
            ankle=feet[int(s>0)][0]/scale
            legs(b,named,(local_matrix(key)@p)[3,:3],ankle,goals,s,0.)
        if n.startswith("foot"):
            goals[n]=b["bind"].copy()
            goals[n][:3,:3]=b["bind"][:3,:3]@feet[int(s>0)][1]
        if n in ("spine","head"):
            head=n=="head"
            turn=(.68 if man else -.60)*change-.061*rock
            pitch=(.09*bow if head else -.57*bow) if man else (-.13*nod+.092*raise_fan if head else -.088*nod)
            pitch+=.017*wait if head else -.031-.045*move
            basis=(local_matrix(key)@p)[:3,:3]@matrix(Z,pitch)@matrix(Y,turn*(.76 if head else .24))
            key["q"]=quaternion(basis@p[:3,:3].T)
        if n.startswith("upper"):
            arm=(local_matrix(key)@p)[3,:3]
            if not man and s<0:
                wrist=np.array([.231-.044*raise_fan,.794+.115*raise_fan+.012*sway+.014*wait,-.10-.023*move])
            else:
                wrist=hip+np.array([.084-s*.094*rock+.216*bow*man,.011+.014*rock*rock,s*(.178+.034*move)])
            hands(b,named,arm,wrist/scale,goals,.021)
        if n in goals:key["q"]=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            sign=s if n.startswith("hand") else (1 if n[-2]=="F" else -1)
            grip=not man and sign<0
            palm=np.array([Z,-X,-Y]) if grip else orientation([.54,-.85,-.085*sign],[0.,0.,-sign])
            if n.startswith(FINGERS):
                # The folded fan runs across her palm at (44,-24) mm
                # from the wrist, with fingers braced against its wrap.
                curl=(dict(thumb=1.0238,index=.6643,middle=.7495,
                           ring=.6584,little=.5562)[n[:-2]] if grip else
                       .079 if n.startswith("thumb") else .216)
                palm=matrix(X,sign*curl*int(n[-1]))@palm
            key["q"]=quaternion(b["bind"][:3,:3]@palm@p[:3,:3].T)
        if n.startswith("skirt") and n.endswith("b") and not man:
            theta=int(n[-2])*pi/4.
            # Follow the front foot without pulling the entire robe out
            # into a cone. Raise the uphill hem when the rear sandal lifts.
            x0,x1=sorted(a[0][0] for a in feet)
            z0=along(t,man)
            x=.3*(x0+x1)+.016+(.135+.224*(x1-x0))*cos(theta)
            lead=.5*(x0+x1)+.018+(.167+.568*(x1-x0))*cos(theta)
            up=max(-.03,floor_y(z0+lead)-floor_y(z0)) if walk else 0.
            c=np.array([x,.34+up+.004*move,.174*sin(theta)])
            key["p"]=(c/scale-p[3,:3])@np.linalg.inv(p[:3,:3])
            angle=(lead-x)/.304
            key["q"]=quaternion(b["bind"][:3,:3]@matrix(Z,angle)@p[:3,:3].T)
        world[b["id"]]=local_matrix(key)@p
        yield key


def movement():
    return bank(rig()[0],[list(pose(i,f)) for i in range(2) for f in range(N)])


if __name__=="__main__":
    out=Path(sys.argv[1])
    out.mkdir(parents=True,exist_ok=True)
    (out/"sanae_gangway.mot").write_bytes(movement())
