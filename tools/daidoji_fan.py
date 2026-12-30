"""Two states of the same lacquered fan, and a map of the indented Crane shore."""
from math import sin,cos,pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from drop_soup_motion import smooth,matrix,quaternion,local_matrix
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from payroll_props import box,plane,precise
from quarry_motion import blend
from sariko_art import stroke
from ushimo_motion import hands
from valley_hands import rig

BLUE=(40,90,134)
INK=(37,42,54)
TEAL=(68,129,142)
PALE=(236,222,194)
GOLD=(210,162,62)
RUST=(166,66,40)


def folding(spread=1.):
    g=Mesh()
    def at(i,r,b=0.):
        a=(i-8.)*.105*spread
        return r*sin(a),r*cos(a),b+(.003 if i%2 else -.0025)
    for i in range(16):
        for a,b,c in [(.076,.086,GOLD),(.086,.188,BLUE if i%2 else (57,111,159)),
                      (.188,.201,PALE),(.201,.206,GOLD)]:
            plane(g,[at(i,a),at(i+1,a),at(i+1,b),at(i,b)],c)
        x,y,z=at(i,.145,-.003)
        for j in range(2):
            k=.013*j
            line(g,(x-.004,y+k,z-.002),(x+.004,y+k+.004,z-.002),.0012,PALE)
    for i in range(17):
        line(g,(0.,0.,0.),at(i,.205,.003),.0028,INK if i%16 else GOLD)
    # A lacquered pivot, short handle, and a red silk knot.
    box(g,0.,-.018,0.,.023,.083,.019,INK)
    g.tube("ink",(0.,0.,-.012),(0.,0.,.012),.008,12,GOLD)
    stroke(g,[(0.,-.056,0.),(.008,-.066,.0),(0.,-.074,.0),(-.008,-.066,.0),(0.,-.056,.0)],RUST,.0028)
    for i in range(-2,3):
        line(g,(0.,-.074,.0),(.004*i,-.114,.0),.0017,RUST)
    return g


def closed():
    g=Mesh()
    box(g,0.,.0095,0.,.024,.019,.263,INK)
    box(g,0.,.010,.063,.032,.016,.126,BLUE)
    for i in (-1,1):
        box(g,.015*i,.01,.0,.004,.019,.263,INK)
        box(g,.015*i,.020,.0,.003,.002,.262,GOLD)
    for j in range(8):
        box(g,-.011+.0031*j,.019,.064,.0016,.002,.122,(84,145,177))
    g.tube('ink',(0.,.015,-.079),(0.,.022,-.079),.006,14,GOLD)
    box(g,0.,.010,.117,.029,.021,.011,PALE)
    stroke(g,[(0.,.009,-.132),(.006,.008,-.138),(.0,.007,-.146),(-.006,.008,-.138),(.0,.009,-.132)],RUST,.0021)
    for i in range(-2,3):
        line(g,(0.,.007,-.146),(.004*i,.002,-.172),.0016,RUST)
    return g


def coast():
    g=Mesh()
    # A temporary writing stand, clear of the neighbouring merchant's path.
    box(g,0.,.797,0.,.506,.05,.612,(132,77,49))
    for s in (-1,1):
        for t in (-1,1):
            box(g,s*.211,.386,t*.258,.046,.772,.052,(100,57,46))
            box(g,s*.211,.034,t*.258,.061,.067,.063,(82,44,36))
        box(g,.247*s,.819,.0,.009,.008,.607,GOLD)
        box(g,.0,.819,.298*s,.501,.008,.007,GOLD)
    box(g,.0,.824,.0,.401,.004,.517,PALE)
    def p(x,z,h=0.):
        return (x,.827+h,z)
    for side in (-1,1):
        line(g,p(side*.185,-.244),p(side*.185,.244),.0014,INK)
        line(g,p(-.185,side*.244),p(.185,side*.244),.0014,INK)
    # The narrow pier runs out through the breakers. The road stays inland.
    for i in range(-15,15):
        shore=lambda n:-.052+.016*sin(n*.9)+.028*cos(n*.47)
        a,b=i*.0156,(i+1)*.0156
        plane(g,[p(-.179,a),p(shore(i),a),p(shore(i+1),b),p(-.179,b)],TEAL)
        line(g,p(shore(i),a),p(shore(i+1),b),.0012,INK)
        if i%3==0:
            stroke(g,[p(-.16,a,.001),p(-.15,a+.007,.001),p(-.119,a+.011,.001)],PALE,.0012)
        road=lambda j:p(.053+.011*cos(j*.4),j*.0156,.001)
        line(g,road(i),road(i+1),.0038,RUST)
    for i in range(10):
        box(g,.044-.019*i,.829,-.029,.017,.002,.033,(148,94,49))
    for s in (-1,1):
        line(g,p(-.14,-.029+s*.016,.003),p(.054,-.029+s*.016,.003),.0018,INK)
        for j in range(3):
            x=.123+.018*sin(2.4*j)
            z=s*(.07+.058*j)
            brush=[p(x-.024,z-.033),p(x+.037,z),p(x-.024,z+.033)]
            plane(g,brush,(108,135,96))
            stroke(g,brush,INK,.0012)
    return g


def motion():
    parts=rig('native_chara/town')
    named={b['name']:b for b in parts}
    rows=[[]for _ in parts]
    for i in range(168):
        # The wrist turns with the fan and steadies as the speaker asks for discretion.
        u=smooth(i,77.,127.);lower=smooth(i,136.,167.)
        a=sin(.531*i)*(1.-u*.84)*(1.-lower)
        glance=smooth(i,0,17)-smooth(i,29,54)
        cover=smooth(i,52,84)*(1.-lower)
        world={};goals={}
        for b,tr in zip(parts,rows):
            n=b['name']
            parent=world.get(b['parent'],np.eye(4))
            k=blend(b['keys'][2186],b['keys'][2186],0.)
            if n in ('spine','head'):
                nod=(-.135*u+.01*a if n=='head'else -.048-.094*u)
                basis=(local_matrix(k)@parent)[:3,:3]@matrix(Z,nod)
                basis=basis@matrix(Y,(-.91 if n=='head'else -.14)*glance)
                k['q']=quaternion(basis@np.linalg.inv(parent[:3,:3]))
            if n.startswith('upper'):
                x=np.array([23.+4.*a+4.*u-12.*lower,79.-6.*u+1.56*cos(.531*i)-20.*lower,19.+3.*lower]) if n[-1]=='F' else np.array([16.,61.,-10.])
                if n[-1]=='F':x=x*(1.-cover)+np.array([17.5+.87*a,91.1+.39*a,5.4])*cover
                hands(b,named,(local_matrix(k)@parent)[3,:3],x,goals)
            if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
            if n=='handF' or (n.startswith(FINGERS) and n[-2]=='F'):
                rot=orientation([.544+.236*a+.22*lower,.807-.179*a-.74*lower,.105],[-.46,.28,-1.])
                if n.startswith(FINGERS):
                    rot=matrix(X,(.38 if n.startswith('thumb') else .666)*int(n[-1]))@rot
                k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
            if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
            tr.append(k)
            world[b['id']]=local_matrix(k)@parent
    return motion_bytes(parts,rows)


ART={'open':folding,'fold':closed,'coast':coast}
# Each rib stays its full length around the same lacquer pivot.
for i in range(10):
    ART['pleat'+str(i)]=lambda i=i:folding(.073+.0927*i)


def files():
    return ['daidoji_'+tag+ext for tag in ART for ext in ('.mdl','.pm')]+['daidoji_fan.mot']


def build(root):
    for tag,make in ART.items():save(root,'daidoji_'+tag,precise(make()))
    (root/'daidoji_fan.mot').write_bytes(motion())


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
