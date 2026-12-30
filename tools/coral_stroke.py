"""An inked charm, a sheathed short blade and the passage onto the Crane junk."""
from math import cos,sin,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import box,precise
from foe_fidgets import motion_bytes
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from drop_soup_motion import smooth,matrix,quaternion,local_matrix
from quarry_motion import blend
from valley_hands import rig
from ushimo_motion import hands
from post_rise import brace

DARK=(44,34,49)
GOLD=(242,184,92)
MILK=(231,221,188)
STEEL=(189,207,219)
HEM=(75,152,183)
CLOTH=(43,85,137)
INK=(153,32,31)
BODY=.01125*np.array([[.991,1.024,.991],[.97*1.045,1.0106,.99*1.045]])
# (role, motion): the two men share physical coordinates, never a replacement costume.
LENGTH=(142,91,91,120,120,169,169)


def line(g,a,b,r,col):
    g.tube('ink',a,b,r,12,col)


def needle():
    g=Mesh()
    line(g,(0.,.001,0.),(0.,.032,0.),.003,INK)
    line(g,(0.,.009,0.),(0.,.045,0.),.006,DARK)
    line(g,(0.,.043,0.),(0.,.209,0.),.0067,(132,81,44))
    for y in (.047,.056,.201):line(g,(0.,y,0.),(0.,y+.005,0.),.0079,GOLD)
    return g


def talisman():
    g=Mesh()
    box(g,0.,-.003,0.,.127,.006,.21,MILK)
    for s in (-1,1):
        box(g,.056*s,0.,0.,.0024,.0004,.193,(106,69,57))
        box(g,0.,0.,.095*s,.115,.0004,.0024,(106,69,57))
        for i in range(5):
            box(g,.043*s,0.,.018*i-.034,.009,.0005,.002,INK)
    return g


def stroke():
    g=Mesh()
    line(g,(0.,0.,0.),(0.,.0006,0.),.0066,INK)
    return g


def blade():
    g=Mesh()
    for i in range(14):
        x=-.081+.0118*i
        line(g,(x,0.,0.),(x+.012,0.,0.),.0163,HEM if i%2 else DARK)
    line(g,(.078,0.,0.),(.095,0.,0.),.019,GOLD)
    line(g,(-.099,0.,0.),(-.081,0.,0.),.052,DARK)
    line(g,(-.101,0.,0.),(-.098,0.,0.),.046,GOLD)
    for i in range(17):
        a,b=i/17,(i+1)/17
        point=lambda t:(-.098-.421*t,.008*t*t,0.)
        line(g,point(a),point(b),.012*(1.-.56*a),STEEL)
        line(g,(point(a)[0],point(a)[1]-.01+.005*a,0.),
             (point(b)[0],point(b)[1]-.01+.005*b,0.),.0034,(255,247,225))
    return g


def sheath():
    g=Mesh()
    line(g,(-.443,0.,0.),(0.,0.,0.),.022,DARK)
    for x in (-.43,-.414,-.14,-.12,-.10,-.014):
        line(g,(x,0.,0.),(x+.012,0.,0.),.0234,GOLD)
    return g


def ring():
    g=Mesh()
    for j in range(24):
        def arc(t,x):
            u=t*pi/12
            return (x,.043*cos(u),.039*sin(u))
        for k in range(5):
            x=.009*(k-2)
            line(g,arc(j,x),arc(j+1,x),.0064,HEM if k in (0,4)else CLOTH)
    return g


def knot():
    g=Mesh()
    for k in range(4):
        x=(k-1.5)*.009
        line(g,(x,0.,-.029),(x,0.,.029),.006,HEM if k in (0,3)else CLOTH)
        for s in (-1.,1.):
            line(g,(x,-.009,0.),(x+.021*s,-.112,.065*s),.006,HEM if k in (0,3)else CLOTH)
    line(g,(-.016,.001,0.),(.016,-.009,0.),.023,CLOTH)
    return g


def fold():
    g=Mesh()
    for j in range(8):line(g,(0.,j*.003,.005*j),(.024,-.115,.017+j*.004),.0045,HEM if j%7==0 else CLOTH)
    return g


def deck(z):
    return 2.0134+.568*min(1.,max(0.,(8.19-z)/1.90))


def board():
    g=Mesh()
    for j in range(9):
        x=(j-4)*.17
        for z,end in ((1.9,6.29),(6.29,8.19)):
            y0=deck(z);y1=deck(end)
            col=(146+(j%3)*11,88,53)
            # Continuous inclined boards cover the rail. The landing is flush.
            a=(x-.084,y0,z);b=(x-.084,y1,end);c=(x+.084,y1,end);d=(x+.084,y0,z)
            quad(g,a,b,c,d,col)
            for f,u in ((a,b),(c,d)):
                low=lambda t:(t[0],t[1]-.08,t[2])
                quad(g,f,low(f),low(u),u,(108,62,32))
    for x in (-.756,.756):
        for z in (3.16,4.72,6.29,7.95):
            line(g,(x,deck(z)-.044,z),(x,deck(z)+.54,z),.029,(95,47,24))
            line(g,(x,deck(z)+.516,z),(x,deck(z)+.571,z),.034,GOLD)
        for z,end in ((3.16,4.72),(4.72,6.29),(6.29,7.95)):
            line(g,(x,deck(z)+.51,z),(x,deck(end)+.51,end),.012,(208,163,104))
    return g


def quad(g,a,b,c,d,col):
    g.quad('ink',[a,b,c,d],col=col)
    g.quad('ink',[d,c,b,a],col=col)


FIGURE=((-.013,.079),(.026,.036),(-.024,.016),(.016,-.019),(-.017,-.058),(.025,-.072))
def tip(f):
    u=max(0.,min(5.,(f-17.)/20.))
    j=min(4,int(u))
    x,z=np.array(FIGURE[j])*(1.-u+j)+np.array(FIGURE[j+1])*(u-j)
    y=.3255+.062*(1.-smooth(f,0.,17.)+smooth(f,117.,139.))
    return np.array([.323+z,y,-.082-x])


def walk(step,s):
    i=min(13,int(step))
    u=step-i
    swing='N'if not i%2 else 'F'
    if s==swing:return i-1+2.*smooth(u,.054,.926),sin(u*pi)**2
    return i,0.


def pose_hand(track,t,s):
    sign=1 if s=='F'else -1
    palm=orientation([1.,0.,0.],[0.,-1.,0.])
    hold=np.array([Y,-X,Z])
    offset=np.array([.0,-5.8,0.])
    curl=.046
    if track==0:
        if s=='N':return tip(t)+Y*.105,hold,np.array([.03,-4.8332,3.5188]),.58
        palm=np.diag([1.,1.,-1.])@palm@np.diag([1.,1.,-1.])
        return np.array([.296,.313,.145]),palm,offset,.065
    if track==2:
        a=smooth(t,10.,78.)
        # The back hand supports the lacquered mouth. The front hand follows the hilt.
        axis=np.array([cos(1.029),0.,-sin(1.029)])
        v=np.array([.195,.881-.037*a,.155])+axis*(-.046 if s=='F'else .348-.246*a)
        turn=orientation([.067,-.686,.724],[-1.,0.,0.])
        return v,turn,np.array([.06,-5.,2.765]),.629
    if track in (1,3,5):
        hand=.39 if track!=5 else .762
        return np.array([.304,hand,.060*sign]),orientation([.982,-.103,0.],[0.,0.,-sign]),np.zeros(3),.236
    if track==4:
        a=smooth(t,6.,55.)-smooth(t,87.,115.)
        b=smooth(t,32.,73.)-smooth(t,83.,116.)
        v=np.array([.107+.214*a,.33+.074*a+.054*sin(pi*a),(.156-.098*b)*sign])
        return v,palm,offset,.284
    return np.array([.144+.048*cos(t*pi/12.)*sign,.671,.174*sign]),palm,offset,.161



def pose(parts,track,t):
    bones={b['name']:b for b in parts}
    visitor=track in (2,4,6)
    seat=track in (0,1,3,4)
    walkon=track>=5
    scale=BODY[int(visitor)]
    step=min(t/12.,14.)
    z0=5.991+step*.229
    phase=sin(step*pi)**2
    hand={s:pose_hand(track,t,s)for s in 'NF'}
    goals={};world={};keys=[]
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        frame=162 if seat else 2186
        k=blend(b['keys'][frame],b['keys'][frame],0.)
        if walkon and n=='pelvis':
            k['p']=np.array(k['p'])-Y*(.103-.019*phase)/scale[1]
        if n in ('spine','head'):
            pitch=-.04
            if n=='head':
                pitch=(-.745+.462*smooth(t,112.,138.)) if not track else -.197
                if visitor:pitch=-.337 if not walkon else -.091
            elif seat:pitch=.05 if track==0 else -.037
            elif track==2:pitch=-.271+.193*smooth(t,8.,74.)
            else:pitch=-.151 if not visitor else -.029
            yaw=(-.084*cos(step*pi)) if walkon else .0
            mat=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        if n.startswith(("thigh","upper")):
            origin=(local_matrix(k)@parent)[3,:3]
            s=n[-1]
            if n.startswith("upper"):
                v,turn,offset,curl=hand[s]
                wrist=v/scale-offset@turn
                hands(b,bones,origin,wrist,goals)
            elif walkon:
                along,rise=walk(step,s)
                x=(along-step)*.229
                y=deck(z0+x)-deck(z0)+.065*rise+5.98*scale[1]
                side=-1. if s=='N' else 1.
                brace(b,bones,origin,np.array([x,y,.069*side])/scale,goals,side)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if seat and n.startswith("foot"):
            mat=b['bind'][:3,:3]@matrix(Z,-1.911)
            k['q']=quaternion(mat@np.linalg.inv(parent[:3,:3]))
        elif walkon and n.startswith("foot"):
            a=-.267 if 6.29<z0<8.19 else 0.
            k['q']=quaternion(b['bind'][:3,:3]@matrix(Z,a)@np.linalg.inv(parent[:3,:3]))
        if n.startswith(('hand',)+FINGERS):
            side=n[-1]if n.startswith('hand')else n[-2]
            v,rot,offset,curl=hand[side]
            if n.startswith(FINGERS):
                if track==0 and side=='N':curl=.398605 if n.startswith('thumb')else .603611 if n.startswith('index')else .655615 if n.startswith('middle')else .882210
                rot=matrix(X,curl*int(n[-1])*(1. if side=='F'else -1.))@rot
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        keys.append(k)
    return keys


ART={'brush':needle,'charm':talisman,'stroke':stroke,'blade':blade,'sheath':sheath,
     'band':ring,'knot':knot,'fold':fold,'board':board}


def files():
    return ['white_escort.mot']+['white_'+n+suffix for n in ART for suffix in ('.mdl','.pm')]


def build(root):
    for n,fn in ART.items():save(root,'white_'+n,precise(fn()))
    parts=rig("native_chara/town")
    tracks=[[]for b in parts]
    for i,count in enumerate(LENGTH):
        for t in range(count):
            for tr,k in zip(tracks,pose(parts,i,t)):
                if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
                tr.append(k)
    (root/'white_escort.mot').write_bytes(motion_bytes(parts,tracks))


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
