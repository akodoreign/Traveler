"""The open cell between the real iron posts, the cut links and Natsuko's route."""
from math import cos,sin,pi
from pathlib import Path
import sys

import numpy as np
from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from camp_shadows_assets import rig
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
import human_fit as h
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from lion_wood import lathe
from river_charge_assets import art
from root_walk import legs
from wall_rites_assets import box,rod
from winter_hearing_assets import SCALE,pose as court

BANK="native_environment/donjon_walk"
SIZE=SCALE["scout"]
KNEEL="native_environment/suitengu_kneel"
KNEE=-.00298
WALK=-.00298
RISE=1.546875-1.521484375
STRIDE=.296
IRON=(57,61,68)
EDGE=(132,140,149)
SHINE=(221,230,238)
RUST=(115,65,41)
BROWN=(107,69,44)
STRAW=(186,142,80)
STONE=(92,94,103)


def inspect_link(f):
    parts=h.motion(KNEEL)
    named={b["name"]:b for b in parts}
    lean=smooth(f,1.,36.)-.622*smooth(f,70.,102.)
    point=smooth(f,12.,48.)-smooth(f,62.,92.)
    poses,aims={},{}
    frames=[]
    for b in parts:
        n=b["name"]
        p=poses.get(b["parent"],np.eye(4))
        k=dict(b["keys"][251])
        if n in ("spine","head"):
            pitch=.94*lean if n=="spine" else .269+.249*lean
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,-pitch)
            k["q"]=quaternion(rot@p[:3,:3].T)
        if n.startswith("upper"):
            s=1. if n.endswith("F") else -1.
            target=np.array([.223,.339,s*.109])
            if s<0:target+=np.array([.216,-.185,-.068])*point
            else:target+=np.array([.051,-.031,.123])*lean
            reach(b,named,(local_matrix(k)@p)[3,:3],(target-KNEE*Y)/SIZE,aims,np.array([-.57,-.681,.62*s]))
        if n in aims:k["q"]=quaternion((aims[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(("hand",)+FINGERS):
            s=1 if n[-1 if n.startswith("hand") else -2]=="F" else -1
            u=point if s<0 else 0.
            rot=orientation([.754-.32*u,-.774-.21*u,0.],[0.,0.,1.])
            if n.startswith(FINGERS):
                curl=.192+.305*u
                if n.startswith("index"):curl=.157-.129*u
                elif n.startswith("thumb"):curl=.456
                rot=matrix(X,s*curl*int(n[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@p[:3,:3].T)
        poses[b["id"]]=local_matrix(k)@p
        frames.append(k)
    return frames


def foot(t,side):
    # The right shoe plants first on block 3. The other foot clears the
    # row before the right shoe moves. The roller remains on its stop.
    marks=(0,2,4,6) if side<0 else (0,1,3,5,6)
    windows=((.4,1.46),(2.53,3.46),(4.53,5.46)) if side<0 else (
        (0.,.37),(1.51,2.48),(3.5,4.48),(5.51,6.))
    x,y=0.,0.
    for j,(a,b) in enumerate(windows):
        u=smooth(t,a,b)
        x+=STRIDE*(marks[j+1]-marks[j])*u
        y+=(.086 if j<2 else .056)*sin(pi*u)
        if side<0 and j<2:y+=RISE*u*(1 if j==0 else -1)
    return np.array([x-t*STRIDE,y,.085*side])


def cross(f):
    t=f/12.
    frames,_=court("step","scout",f,72)
    parts,named=rig()
    world,goals={},{}
    for b,k in zip(parts,frames,strict=True):
        n=b["name"]
        p=world.get(b["parent"],np.eye(4))
        if n.startswith("thigh"):
            s=1 if n.endswith("F") else -1
            ankle=foot(t,s)/SIZE+Y*(6.018-.018*s)
            legs(b,named,(local_matrix(k)@p)[3,:3],ankle,goals,s,0.)
        if n in goals:k["q"]=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n=="head":
            look=.43*(1.-smooth(t,3.4,5.7))
            rot=(local_matrix(k)@p)[:3,:3]@matrix(Z,-look)
            k["q"]=quaternion(rot@p[:3,:3].T)
        world[b["id"]]=local_matrix(k)@p
    return frames


def motion():
    rows=[inspect_link(f) for f in range(103)]
    rows.extend(cross(f) for f in range(73))
    return bank(rig()[0],rows)

def grate(g):
    # The hinge wraps the eastern edge of the real western pier. Swing
    # the leaf into the empty cell between the existing uprights.
    a=.909
    ux,uz=cos(a),sin(a)
    def point(v,y):return np.array([.068+v*ux,y,.036+v*uz])
    rod(g,(.062,.055,.041),(.062,1.665,.041),.044,IRON)
    for y in (.236,.827,1.404):
        box(g,.018,y-.035,0.,.147,.07,.177,RUST)
        rod(g,(.068,y-.057,.036),(.068,y+.057,.036),.064,EDGE)
    for i in range(11):
        x=i*.137
        rod(g,point(x,.144),point(x,1.526),.034 if i in (0,10) else .022,IRON)
    for y in (.159,.789,1.5):
        rod(g,point(0.,y),point(1.37,y),.049,(95,76,65),8)
        for i in range(11):
            u=point(i*.137,y)
            rod(g,u+[.026,0.,-.026],u+[.048,0.,-.048],.011,EDGE)
    rod(g,point(.085,.2),point(1.3,1.472),.022,IRON)
    rod(g,point(1.17,.863),point(1.481,.863),.027,RUST)
    box(g,.806,1.577,0.,1.55,.118,.136,(75,75,79))
    for x in (.09,1.508):box(g,x,1.54,0.,.163,.17,.157,IRON)


def link(g,x,z,angle,tilt,cut=False):
    u=np.array([cos(angle),0.,sin(angle)])
    v=np.array([-sin(angle)*cos(tilt),sin(tilt),cos(angle)*cos(tilt)])
    r=.0273 if cut else .021
    w=.072
    center=np.array([x,r+w*abs(sin(tilt)),z])
    # Sweep the wire continuously, sharing each ring at the turns.
    rings=[(center+.077*u+w*v,v)]
    steps=16
    for j in range(steps+1):
        t=j*pi/steps
        n=-sin(t)*u+cos(t)*v
        rings.append((center-.077*u+w*n,n))
    rings.append((center+.077*u-w*v,-v))
    if not cut:
        for j in range(1,steps):
            t=j*pi/steps
            n=sin(t)*u-cos(t)*v
            rings.append((center+.077*u+w*n,n))
    axis=np.cross(u,v)
    pos,tri,nor=[],[],[]
    for i,(o,n) in enumerate(rings):
        for j in range(steps):
            t=j*2*pi/steps
            radial=cos(t)*n+sin(t)*axis
            pos.append(o+r*radial)
            nor.append(radial)
            if cut and i==len(rings)-1:continue
            l=i*steps
            h=((i+1)%len(rings))*steps
            k=(j+1)%steps
            tri.extend(((l+j,h+j,h+k),(l+j,h+k,l+k)))
    g.tris("ink",pos,tri,[(0.,0.)]*len(pos),col=IRON,nor=nor)
    if cut:
        for s in (-1,1):
            p=center+s*w*v
            # Freshly filed metal interrupts the dark oxide. Thin parallel
            # scrapes across each exposed end catch the light.
            q=p+.077*u
            rod(g,q-.009*u,q+.0005*u,r+.0004,SHINE,16)
            for i in range(-2,3):
                mid=q+.0007*u+.009*i*v
                rod(g,mid-.015*Y,mid+.015*Y,.0008,EDGE,6)


def cell():
    g=Mesh()
    grate(g)
    # First chain. Natsuko points to the bright southern end of this link.
    link(g,.933,-.8264,0.,0.,True)
    link(g,.692,-.8264,0.,1.29)
    link(g,.449,-.827,0.,0.)
    link(g,.206,-.827,0.,1.16)
    # The torn continuation bends back towards its anchor in the wall.
    link(g,1.157,-.773,pi+.281,0.,True)
    link(g,1.363,-.66,-2.416,-1.125)
    link(g,1.47,-.462,-1.738,.0)
    link(g,1.488,-.226,-1.57,1.19)
    box(g,1.532,.021,-.089,.16,.229,.061,IRON)
    rod(g,(1.509,.078,-.025),(1.509,.078,-.156),.026,EDGE)
    return g


def casks():
    g=Mesh()
    # Little variations in the stave tints keep the joinery legible even
    # in the weak torchlight inside the approach.
    for i in range(23):
        if 8<=i<=14:continue
        box(g,(i-11)*.166,0.,-.076,.163,2.32,.078,(91+(i*17)%28,63+(i*11)%17,44))
    for x in (-.628,.628):
        box(g,x,0.,.001,.112,2.235,.142,(53,40,30))
        for y in (.13,1.853):box(g,x,y,.004,.129,.058,.145,IRON)
    box(g,0.,1.874,-.018,3.882,.118,.188,BROWN)
    box(g,0.,1.992,-.076,1.19,.328,.078,(105,70,43))
    for j,(x,z) in enumerate(((-1.006,.327),(1.105,.485),(1.699,.346),(.931,1.121))):
        lathe(g,[(0.,0.),(.261,0.),(.284,.1),(.304,.364),(.289,.621),(.261,.702),
                 (.239,.708),(.23,.689),(0.,.689)],[(113,83,55),STRAW,(148,103,62),(158,114,65)],32,x,z)
        for y,r in ((.038,.27),(.114,.284),(.55,.295),(.643,.286)):
            for i in range(3):
                v=y+i*.013
                lathe(g,[(r,v),(r+.014,v+.004),(r+.014,v+.011),(r,v+.014)],
                      [BROWN,STRAW,(127,96,61)],32,x,z)
        for i in range(18):
            t=i*pi/9.
            def edge(r,h):return (x+r*cos(t),h,z+r*sin(t))
            rod(g,edge(.266,.032),edge(.309,.358),.004,BROWN,6)
            rod(g,edge(.309,.358),edge(.264,.679),.004,BROWN,6)
        # Cream labels stamped with a blue crab and red maker's seal.
        box(g,x,.213,z+.305,.228,.246,.006,(219,196,142))
        mark=(31,62,77)
        box(g,x,.307,z+.311,.105,.061,.003,mark)
        for s in (-1,1):
            for i in range(3):
                rod(g,(x+s*.026,.321+i*.013,z+.313),(x+s*.081,.29+i*.021,z+.313),.005,mark,6)
            rod(g,(x+s*.026,.352,z+.313),(x+s*.069,.396,z+.313),.009,mark,8)
        box(g,x-.078,.23,z+.312,.032,.029,.005,(162,42,24))
    # Half a heel, then a broken edge of grey clay on alternating stones.
    for j in range(6):
        z=.14+.316*j
        x=(.079 if j%2 else -.093)+.055*sin(j*.917)
        for i in range(39):
            a=i*3.88+j*2.47
            r=.014+.079*i/39
            size=.013+.006*sin(17.*a)
            lathe(g,[(size,.001),(size*.92,.0038),(0.,.005)],
                  [(71,69,75),(120+j,118+j,121+j)],6,
                  x+cos(a)*r*.692,z+sin(a)*r*1.214)
    return g


def panel():
    g=Mesh()
    for j in range(7):
        x=(j-3)*.163
        box(g,x,0.,-.134,.16,1.87,.104,(87+j*6,64+j*2,38))
        for i in range(4):
            box(g,x+.031*i-.047,.11*(j%3),-.081,.002,1.402,.001,(75,55,35))
    for y in (.133,1.646):
        box(g,0.,y,-.065,1.119,.092,.052,BROWN)
        for s in (-1,1):rod(g,(s*.472,y+.046,-.043),(s*.472,y+.046,-.033),.016,EDGE)
    box(g,.419,.775,-.064,.096,.21,.047,IRON)
    rod(g,(.419,.831,-.041),(.419,.831,.005),.015,EDGE)
    return g


def roller():
    g=Mesh()
    # The third stone holds the latch shut. Keep the cylinder on the
    # upper stops so that nobody takes an off-script hit.
    for s in (-1.,1.):
        x=1.458*s
        box(g,x,.0,0.,.162,2.19,.226,STONE)
        box(g,x,.0,0.,.303,.165,.334,(65,65,66))
        box(g,x,1.629,0.,.207,.168,.301,IRON)
        box(g,x,2.09,0.,.218,.136,.297,RUST)
        rod(g,(x-.19,1.946,0.),(x+.19,1.946,0.),.071,EDGE)
        rod(g,(x,.206,.118),(x,1.739,.118),.017,EDGE)
        box(g,x,.175,.12,.114,.117,.063,IRON)
    for j in range(7):
        x=-1.295+j*.37
        rod(g,(x,1.946,0.),(x+.365,1.946,0.),.249,
            (100+j*2,98+j*2,93+j*2),22)
        if j not in (1,5):
            rod(g,(x,1.946,0.),(x+.044,1.946,0.),.259,IRON,22)
    for j in range(12):
        a=j*pi/6.
        z=.248*cos(a)
        y=1.946+.248*sin(a)
        rod(g,(-1.297,y,z),(1.295,y,z),.011,(78,73,65),6)
    for s in (-1.,1.):
        box(g,s*1.452,1.832,-.154,.073,.224,.041,RUST)
        box(g,s*1.452,1.848,-.187,.11,.031,.036,EDGE)
    return g


def dust():
    # A shallow spill over the three original jade insets. The central
    # ridge wanders, but the whole face of each inset stays buried.
    g=Mesh()
    random=np.random.default_rng(149226)
    u=random.uniform
    pts,faces,tints=[],[],[]
    length,width=128,20
    for i in range(length+1):
        x=.81*(2*i/length-1)
        low=.125+.012*sin(22*x)+u(-.011,.011)
        high=.118+.013*sin(34*x)+u(-.011,.011)
        ridge=.013*sin(14*x)-.006*cos(47*x)
        for j in range(width+1):
            t=j/width
            z=high*t-low*(1-t)
            dx=x+u(-.003,.003)
            r=abs(z-ridge)
            taper=min(smooth(abs(z),.05,low if z<0 else high),1.)
            weight=(1.-taper)*(1.-smooth(abs(dx),.709,.805))
            y=(.029+.015*np.exp(-830*r*r)+.003*sin(31*x)+u(-.004,.004))*weight
            pts.append((dx,y,z))
            tone=u(-18,20)+70*(weight-.58)-r*78
            tints.append((92+tone,170+tone,98+tone*.74))
            if j==width or i==length:continue
            a=i*(width+1)+j
            b=a+width+1
            faces.extend(((a,a+1,b),(b,a+1,b+1)))
    g.tris("ink",pts,faces,[(0.,0.)]*len(pts),col=tints)
    # Chips lie on the heap or scatter on the adjacent rock.
    colors=[(126,190,139),(174,222,155),(57,146,89),(84,160,113)]
    for k in range(1100):
        if k<650:
            x,y,z=pts[int(u(0,len(pts)))]
        else:
            x,y,z=u(-.853,.854),0.,(-1 if k%2 else 1)*(.096+.098*u(0,1)**2)
        size=.002+.005*u(0,1)**3
        lathe(g,[(size,max(0.,y-size*.87)),(.95*size,y+.001),(0.,y+.71*size)],
              [colors[k%4],colors[(k+1)%4]],5,x,z)
    return g


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for make in (cell,casks,panel,roller,dust):art(folder,"donjon_"+make.__name__,make())
    (folder/"donjon_walk.mot").write_bytes(motion())


if __name__=="__main__":
    build(Path(sys.argv[1]))
