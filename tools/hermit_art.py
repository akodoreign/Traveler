"""Lacquer, tea, fire-roasted chestnuts and Mamoru's second silhouette."""
from math import sin,cos,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box,precise
from quarry_motion import blend
from ushimo_motion import hands

DARK=(48,33,32)
COPPER=(156,78,39)
LACQUER=(134,38,26)
BLACK=(33,27,29)
WOOD=(212,153,85)
CREAM=(232,222,166)
GOLD=(213,163,69)
LIGHT=(255,201,103)
OIL=(167,98,29)
JADE=(74,127,96)
TEAL=(44,78,68)
SHADOW=(21,12,28)


def turn(g,x,y,z,rows,n=24):
    for j in range(n):
        for i,(_,_,col) in enumerate(rows[:-1]):
            pts=[]
            for r,k in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]:
                d,h,c=rows[r]
                t=2.*pi*k/n
                pts.append((x+d*cos(t),y+h,z+d*sin(t)))
            g.quad("ink",pts,col=col)


def cup():
    g=Mesh()
    turn(g,0.,0.,0.,[(.001,0.,BLACK),(.024,0.,LACQUER),(.026,.011,DARK),
                      (.043,.014,TEAL),(.046,.046,JADE),(.047,.052,CREAM),
                      (.047,.063,GOLD),(.046,.067,GOLD),(.04,.067,TEAL),
                      (.038,.015,DARK),(.001,.015,TEAL)])
    return g


def pot():
    g=Mesh()
    turn(g,0.,.0,0.,[(.001,0.,BLACK),(.051,0.,DARK),(.052,.009,COPPER),
                      (.065,.015,BLACK),(.078,.035,TEAL),(.081,.058,GOLD),
                      (.081,.064,JADE),(.076,.092,TEAL),(.047,.109,GOLD),
                      (.05,.114,JADE),(.038,.119,JADE),(.009,.123,BLACK),
                      (.012,.13,GOLD),(.008,.134,GOLD),(.001,.134,GOLD)])
    for i in range(16):
        def a(t):return (.074*cos(t),.078+.086*sin(t),.0)
        v=i*pi/16
        line(g,a(v),a(v+pi/16),.008,WOOD if i%4 else DARK)
        h=2.*v
        line(g,(.080*sin(h),.068,.080*cos(h)),(.077*sin(h+.172),.084,.077*cos(h+.172)),.0037,CREAM)
    line(g,(.0,.059,-.063),(.0,.079,-.123),.023,TEAL)
    line(g,(.0,.079,-.123),(.0,.111,-.156),.014,JADE)
    line(g,(.0,.111,-.156),(.0,.114,-.163),.015,GOLD)
    return g


def stick():
    g=Mesh()
    line(g,(.088,-.017,-.028),(-.738,.144,.227),.0087,WOOD)
    for n in range(3):
        x=-.488-.081*n
        turn(g,x,-.194*x,-.307*x,[(.003,-.029,BLACK),(.027,-.023,DARK),
            (.036,-.008,COPPER),(.035,.008,COPPER),(.029,.024,GOLD),(.011,.032,WOOD),
            (.003,.033,DARK)],9)
        line(g,(x-.027,-.194*x+.025,-.307*x),(x+.02,-.194*x+.026,-.307*x+.006),.005,BLACK)
    return g


def shadow():
    g=Mesh()
    turn(g,.0,.64,.0,[(.015,-.354,SHADOW),(.147,-.283,SHADOW),(.17,-.219,SHADOW),
                   (.116,-.084,SHADOW),(.157,.024,SHADOW),(.107,.173,SHADOW),
                   (.16,.316,SHADOW),(.111,.404,SHADOW),(.009,.426,SHADOW)],16)
    for sign in (-1,1):
        for i in range(4):
            p=(.052*sign,.431+.135*i,.0)
            knee=(sign*(.477+.065*i),.68+.218*i,.057)
            end=(sign*(.741+.089*i),.065+.224*i,.153+.042*i)
            line(g,p,knee,.026,SHADOW)
            line(g,knee,end,.022,SHADOW)
    return g


def eyes():
    g=Mesh()
    for sign in (-1,1):
        for k in range(3):
            x=sign*(.012+.023*k)
            y=.004-.005*k*k
            z=.002-.006*k
            line(g,(x-.01,y,z),(x+.009,y+.002,z),.006,BLACK)
            line(g,(x-.006,y,z+.004),(x+.005,y,z+.004),.0037,LIGHT)
    return g


def surface():
    g=Mesh()
    turn(g,0.,0.,0.,[(.001,0.,OIL),(.036,0.,OIL),(.039,.0005,LIGHT),(.039,.001,CREAM)])
    return g


def tea():
    g=Mesh()
    line(g,(0.,0.,0.),(0.,-1.,0.),.0053,OIL)
    line(g,(.002,.0,.003),(.002,-1.,.003),.0027,LIGHT)
    return g


FORMS={"roast":stick,"tea":tea,"surface":surface,"pot":pot,"cup":cup,"shade":shadow,"eyes":eyes}


def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for frame in range(8*60):
        shot,i=divmod(frame,60)
        t=smooth(i,0,53)
        pulse=sin(t*pi)
        head=0.;turn=0.;lean=.044+.031*pulse
        seated=shot<5
        wrist=lambda side:(8.,61.,14.*side)
        if shot==0:
            lean=.115+.064*pulse
            head=-.227
            wrist=lambda s:(21.+9.*pulse,27.+5.*pulse,10.)if s>0 else(13.,22.,-13.)
        if shot==1:
            lean=.126-.1*t
            head=-.227+.423*t
            turn=-.487*t
            wrist=lambda s:(21.,27.,10.)if s>0 else(13.,22.,-13.)
        if 2<=shot<=4:
            offer=t if shot==2 else 1.
            lift=t if shot==3 else 1. if shot==4 else 0.
            lean=.07+.106*offer+.175*(t if shot==4 else 0.)
            lower=t if shot==4 else 0.
            head=-.08+.116*lift+.244*lower
            turn=.08*lift
            wrist=lambda s:(13.,22.,13.)if s>0 else(
                13.+15.*offer-10.*lift+4.*lower,24.+8.*offer+11.*lift-11.*lower,-11.+5.*offer-3.*lower)
        if shot==5:
            lean=.08+.615*t
            head=.13*t
            wrist=lambda s:(10.+6.*t,62.-21.*t,s*17.)
        if shot==6:
            lean=.168+.213*t
            head=-.041
            wrist=lambda s:(13.+11.*t,71.-12.*t,s*8.)
        if shot==7:
            lean=.099
            turn=.427*t
            wrist=lambda s:(16.+16.*t,64.+21.*t,11.)if s>0 else(9.,61.,-12.)
        world={};goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2360 if seated else 2186]
            key=blend(base,base,0.)
            if name in ("spine","head"):
                a=(local_matrix(key)@p)[:3,:3]
                rot=a@matrix(np.array([0.,0.,1.]),-lean if name=="spine"else head)
                if name=="head":rot=rot@matrix(np.array([0.,1.,0.]),turn)
                rot=rot@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(rot/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                loc=(local_matrix(key)@p)[3,:3]
                goal=wrist(1. if name[-1]=="F" else -1.)
                hands(b,named,loc,np.array(goal),goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


def build(root):
    for tag,fn in FORMS.items():
        save(root,"mamoru_"+tag,precise(fn()))
    write(root/"mamoru_hands.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
