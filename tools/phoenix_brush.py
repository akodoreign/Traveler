"""Two seated figures, one volume and a brief handwritten note."""
from math import pi,sin,cos
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from court_frames import PROJECT
from human_fit import read
from motfile import load
from drop_soup_motion import smooth,matrix,quaternion,local_matrix
from desk_pose import desk_keys
from quarry_motion import blend
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from ushimo_motion import hands
from foe_fidgets import motion_bytes

DRESS=.01125*np.array([[.955,.9715,.955],[.943,.939,.943]])
SEATS=(21.49,22.51)
LIFT=(.0006,-.0107)
DOWN=2.3226
RETURN=2.346
REST=np.array([21.844,2.362,6.744])
# Two brush characters for shade. Points run right and down on the slip.
LINES=[(1,1,1,9),(1,1,8,1),(8,1,8,9),(2,5,8,5),(1,9,8,9),
       (1,13,1,22),(1,13,3,13),(3,13,2,16),(2,16,3,18),(3,18,2,19),
       (6,12,3,15),(6,12,9,15),(5,15,7,15),(4,16,8,16),(8,16,7,17),
       (4,18,8,18),(3,19,9,19),(6,19,4,21),(4,21,8,21),(7,20,9,22)]
START=268
WROTE=START+len(LINES)*6
N=488
def point(u,v):
    return np.array([21.874-.0045*v,DOWN,6.984-.0045*u])
def phase(a,b,t,h=0.):
    u=smooth(t,0.,1.)
    return a+(b-a)*u+Y*h*4.*u*(1.-u)
def brush(t):
    if t<248.:return REST
    first=point(*LINES[0][:2])
    def dip(paper,t):
        u=smooth(t,0.,1.)
        v=smooth(u,.14,.92)
        return REST+(paper-REST)*v+Y*.085*4.*u*(1.-u)
    if t<START:return dip(first,(t-248.)/20.)
    if t>=WROTE:return dip(point(*LINES[-1][2:]),1.-(t-WROTE)/19.)
    i=int((t-START)//6)
    a,b,c,d=LINES[i]
    s=t-START-i*6
    if s<=4.:return phase(point(a,b),point(c,d),s/4.)
    if i==len(LINES)-1:return point(c,d)
    return phase(point(c,d),point(*LINES[i+1][:2]),(s-4.)/2.,.008)
def book(f):
    u=smooth(f,22.,72.)
    return np.array([21.925+.198*u,RETURN-.002*smooth(u,.722,.814),7.055])
def space(p,guest):
    return np.array([p[2]-7.,p[1]-2.-LIFT[guest],p[0]-SEATS[guest]])*([1.,1.,-1.]if guest else [-1.,1.,1.])
def target(f,guest,side):
    s=1. if side=='N'else -1.
    # Leave the free palm at the table's edge, clear of both ink and book.
    surface=.329 if guest or f>=72 else .320
    rest=np.array([s*.155,surface-LIFT[guest]+(.00224 if s>0 and not guest and f>=72 else .0),
                   .273 if guest else .247 if f<72 else .296])
    if guest:
        cover=space(book(f)+np.array([.122,.02344,.163 if s>0 else -.163]),guest)
        if f<90:return phase(rest,cover,(f-41.)/49.,.058)
        if s<0:return cover
        palm=np.array([.349,.527,.286])
        if f<167:return phase(cover,palm,(f-102.)/65.,.085)
        if f<207:return palm+Y*.015*sin((f-167)*pi/40)
        return phase(palm,cover,(f-207.)/40.,.097)
    cover=space(book(f)+np.array([-.128,.02344,-.151 if s>0 else .144]),guest)
    if f<22:return phase(rest,cover,(f-1.)/19.,.047)
    if f<75:return cover
    if f<219 or s<0:return phase(cover,rest,(f-75.)/24.,.045)
    grip=space(brush(f),False)+.105*Y
    # The closed fingers meet the upright brush from above the cap.
    high=grip+Y*.145
    if f<233:return phase(rest,high,(f-217.)/16.,.035)
    if f<247:return phase(high,grip,(f-233.)/13.)
    if f<410:return grip
    if f<422:return phase(grip,high,(f-410.)/12.)
    return phase(high,rest,(f-422.)/18.,.036)

def basis(guest,s,f):
    palm=orientation([.972,-.232,-.014],[0.,-1.,0.])@matrix(X,.14)
    if guest and s=='N':
        t=smooth(f,104.,166.)*(1.-smooth(f,207.,244.))
        palm=orientation([.972-.29*t,-.232+.27*t,-.014-.672*t],[0.,-1.,0.])@matrix(X,.14+.157*t)
    if s=='F':
        mirror=np.diag([1.,1.,-1.])
        return mirror@palm@mirror
    return palm

def pose(parts,f,guest):
    bind={b['name']:b for b in parts}
    scale=DRESS[int(guest)]
    goals={}
    wrists={}
    angles={}
    for s in ('F','N'):
        sign=-1. if s=='F'else 1.
        v=target(f,guest,s)
        rot=basis(guest,s,f)
        detail=not guest and s=='N'
        pinch=smooth(f,216.,232.)*(1.-smooth(f,422.,439.)) if detail else 0.
        grip=np.array([.81,-8.05,-.149*sign])
        if pinch:
            # Turn the palm toward the upright brush as it leaves the ink.
            src=dict(q=quaternion(rot),p=X,s=Y)
            dst=dict(q=quaternion(np.array([Y,-X,Z])),p=X,s=Y)
            rot=local_matrix(dict(blend(src,dst,pinch),s=np.ones(3)))[:3,:3]
            grip=grip*(1.-pinch)+pinch*np.array([.03,-4.8332,3.5188])
        height=.01151 if guest else .01304
        v=v+(1.-pinch)*np.array([.0,height,-.0075])
        wrists[s]=np.array([v[2],v[1],-v[0]])/scale-grip@rot
        angles[s]=(rot,pinch)
    turn=smooth(f,93.,140.)*(1.-smooth(f,205.,242.))
    talk=smooth(f,414.,442.)-.191*smooth(f,443.,480.)
    nod=sin(smooth(f,177.,210.)*pi)+sin(smooth(f,445.,477.)*pi)
    # Lean with the moving book, then settle back before looking up.
    reach = 0. if guest else (.32*smooth(f,22.,69.)*(1.-smooth(f,76.,111.))
                              + .045*smooth(f,216.,239.)*(1.-smooth(f,413.,435.)))
    world={}
    keys=[]
    for b,k in desk_keys(parts, lift=5.):
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        if n in ('spine','head'):
            head=n=='head'
            pitch=(-.284+.41*turn-.098*nod+(.05 if guest else .416)*talk if head else .04-reach)
            yaw=(.73 if head else .188)*turn*(1. if guest else -1.)
            if not guest:yaw+=.285*smooth(f,200.,231.)*(1.-smooth(f,386.,420.)) if head else 0.
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith('foot'):
            mat=b['bind'][:3,:3]@matrix(Z,-2.086 if guest else -1.911)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith('upper'):
            a=(local_matrix(k)@parent)[3,:3]
            side=n[-1]
            hands(b,bind,a,wrists[side],goals)
            arm=goals['fore'+side]
            if not guest:
                # Turn the elbow outward over the rim, without moving the wrist.
                turnArm=smooth(f,42.,55.)*(1.-smooth(f,65.,84.))
                axis=matrix(wrists[side]-a,-.045*turnArm if side=='F'else .224+.236*angles[side][1])
                arm[3,:3]=a+(arm[3,:3]-a)@axis
                arm[:3,:3]=arm[:3,:3]@axis
                goals[n][:3,:3]=goals[n][:3,:3]@axis
            offset=wrists[side]-arm[3,:3]
            twist=(-.98 if side=='N' else .91)
            arm[:3,:3]=arm[:3,:3]@matrix(offset,twist)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n.startswith(('hand',)+FINGERS):
            s=n[-1] if n.startswith('hand')else n[-2]
            r,pinch=angles[s]
            sign=1. if s=='N'else -1.
            if n.startswith(FINGERS):
                j=int(n[-1])
                curl=.123 if n.startswith(('ring','little'))else .081 if n.startswith('thumb')else .048
                angle=pinch*(.398605 if n.startswith('thumb') else .603611 if n.startswith('index') else .655615 if n.startswith('middle') else .882210)+(1.-pinch)*curl
                r=matrix(X,-sign*angle*j)@r
            k['q']=quaternion(b['bind'][:3,:3]@r@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        keys.append(k)
    return keys

def motion():
    with TemporaryDirectory()as folder:
        file=Path(folder)/'town.mot'
        file.write_bytes(read('resource/native_chara/town.mot'))
        parts=load(file)['parts']
    tracks=[[]for _ in parts]
    for guest in (False,True):
        for f in range(N):
            for tr,k in zip(tracks,pose(parts,f,guest)):
                if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
                tr.append(k)
    return motion_bytes(parts,tracks)
def build(root):
    (root/'phoenix_shade_leaf.mot').write_bytes(motion())
if __name__=='__main__':build(PROJECT/'resource/native_environment')
