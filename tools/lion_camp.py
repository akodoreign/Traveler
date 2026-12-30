"""East bank, the Crane colours, sharpening the blade and taking a seat."""
from math import cos,sin,pi
import numpy as np
from court_frames import save,PROJECT
from borders.mesh import Mesh
from payroll_props import box,precise
from sleet_tube import BLACK,LAC,GOLD,TIMBER,WOOD,PAPER,MARK
from kitsuki_hands import X,Y,Z,FINGERS,orientation
from phoenix_brush import basis
from ushimo_motion import hands
from valley_hands import rig
from quarry_motion import blend
from drop_soup_motion import local_matrix,quaternion,smooth,matrix
from foe_fidgets import motion_bytes
from post_rise import brace

CLOUD=(237,243,252)
BLUE=(49,109,159)
BLUE2=(79,159,188)
CAMP=(142,80,41)
TAN=(231,165,67)
IRON=(94,112,142)
BLADE=(209,222,242)
SLATE=(118,126,131)
SCALE=.01125*np.array([1.04,1.018,1.04])


def flag():
    g=Mesh()
    box(g,0.,1.53,0.,.054,3.185,.054,BLACK)
    for height in (1.17,1.921,2.21,2.82,3.048):
        box(g,0.,height,0.,.068,.056,.067,GOLD)
    box(g,.338,2.99,0.,.832,.041,.039,WOOD)
    for i in range(4):box(g,.134+.177*i,2.94,0.,.048,.117,.016,CLOUD)
    for i in range(10):
        x=.123+.062*i
        box(g,x,2.031,0.,.0623,1.738-.04*cos(i*.699),.016,BLUE2 if i%3 else BLUE)
    for y in (1.244,2.82):box(g,.402,y,0.,.62,.035,.025,CLOUD)
    for x in (.104,.703):box(g,x,2.031,0.,.02,1.743,.025,CLOUD)
    for i in range(26):
        a=i*2*pi/26.;b=(i+1)*2*pi/26.
        g.tube("ink",(.401+.24*sin(a),2.42+.24*cos(a),.012),(.401+.24*sin(b),2.42+.24*cos(b),.012),.008,5,CLOUD)
    for s in (-1,1):
        for j in range(5):
            g.tube("ink",(.401+s*.03,2.36,.018),(.401+s*(.206-.026*j),2.51+.017*j,.018),.013,5,CLOUD)
    g.tube("ink",(.401,2.30,.02),(.401,2.589,.02),.018,8,CLOUD)
    g.tube("ink",(.401,2.57,.02),(.322,2.56,.02),.011,6,BLACK)
    g.tube("ink",(.401,2.56,.02),(.401,2.591,.02),.023,8,LAC)
    return g


def shore():
    g=Mesh()
    for i in range(23):
        x=i-11
        box(g,x,.59,-.856,1.001,1.18,1.61,(115,110,94))
        for j in range(4):
            a=sin(i*7+j*2.4)
            z=-.25+j*.081
            r=.223+.046*a
            g.tube("ink",(x-.381+.25*j,.391,z),(x-.514+.25*j,1.136-.11*j+r*.08,z+.046),r,7,SLATE if j!=1 else (155,144,128))
        box(g,x,.51,-4.765,1.001,1.316,6.513,(134,134,103))
        for j in range(2):
            a=sin(i*23+j*2.4)
            z=-4.-2.2*j-.519*a
            h=2.28+.61*a+.46*j
            g.tube("ink",(x,1.08,z),(x+.37*a,1.23+h,z-.094),1.261,7,(84,87,101) if j else (94,107,104))
            for k in range(3):
                g.tube("ink",(x,1.4+k*.48,z+1.742),(x+.07,2.01+k*.48,z+1.64),.748-k*.192,8,(63+k*4,81+k*9,66+k*4))
    return g


def shelter():
    g=Mesh()
    for s in (-1.,1.):
        for z in (-.938,.687):
            box(g,1.838*s,.976,z,.077,1.952,.077,TIMBER)
            box(g,1.838*s,1.932,z,.114,.119,.114,GOLD)
        box(g,1.834*s,.989,-.127,.032,1.912,1.606,CAMP)
        box(g,1.451*s,.991,-.925,.754,1.933,.032,TAN)
        box(g,1.156*s,.991,-.902,.046,1.921,.018,LAC)
        box(g,1.024*s,1.005,.612,1.744,1.825,.088,CAMP)
        g.quad("ink",[(0.,2.645,-1.149),(0.,2.645,.868),(1.969*s,1.917,.868),(1.969*s,1.917,-1.149)],col=TAN)
        g.tris("ink",[(0.,2.645,-1.131),(1.964*s,1.917,-1.131),(0.,1.917,-1.131)],[[0,2,1],[0,1,2]],[(0.,0.),(1.,0.),(0.,1.)],TAN)
        g.tube("ink",(0.,2.641,-1.144),(1.958*s,1.915,-1.144),.031,7,LAC)
    box(g,0.,.991,.671,3.72,1.972,.026,TAN)
    box(g,0.,1.925,-1.088,3.951,.104,.154,BLACK)
    box(g,0.,1.925,-1.169,3.951,.032,.017,GOLD)
    box(g,0.,.005,0.,1.746,.01,1.217,MARK)
    box(g,0.,.012,0.,1.701,.006,1.186,(193,174,112))
    return g


def blade():
    g=Mesh()
    for x in (-.197,.44):
        box(g,x,.021,0.,.194,.042,.282,BLACK)
        box(g,x,.373,0.,.066,.71,.058,TIMBER)
        box(g,x,.503,0.,.072,.052,.064,GOLD)
        box(g,x,.730,0.,.119,.037,.082,BLACK)
    g.tube("ink",(-.328,.763,0.),(-.082,.763,0.),.016,16,BLACK)
    for i in range(8):
        x=-.318+.029*i
        g.tube("ink",(x,.756,.014),(x+.015,.773,.014),.004,5,GOLD)
    g.tube("ink",(-.092,.763,0.),(-.076,.763,0.),.051,16,GOLD)
    box(g,.277,.763,0.,.705,.031,.008,IRON)
    box(g,.277,.779,0.,.705,.003,.008,BLADE)
    g.tris("ink",[(.625,.78,.004),(.625,.748,.004),(.715,.78,.004)],[[0,1,2],[0,2,1]],[(0.,0.),(1.,0.),(0.,1.)],BLADE)
    return g


def stone():
    g=Mesh()
    box(g,0.,.012,0.,.084,.024,.056,SLATE)
    box(g,0.,.026,0.,.078,.005,.052,(169,150,121))
    return g


def travel(f):return .134-.111*cos(2.*pi*f/51.)


def grip(side,f):
    r=basis(False,side,284.)@matrix(Z,-.257)
    sign=-1 if side=='N'else 1
    target=[.282,.809+.01266,-travel(f)]if sign<0 else [.282,.779+.0123,.197]
    return np.array(target)/SCALE-np.array([.81,-8.05,.149*sign])@r,r


def scene(parts,f,sit):
    bind={b["name"]:b for b in parts}
    world={};goals={};rots={}
    u=smooth(f,4.,84.)if sit else 0.
    for b in parts:
        n=b["name"]
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2360],u)
        if n in ("spine","head"):
            a=local_matrix(k)@parent
            pitch=(-.15 if sit else -.41)if n=='head'else(-.03 if sit else -.171)
            if sit and n=='head':pitch+=.23*smooth(f,73.,97.)
            yaw=.193*sin(f*pi/50)if not sit and n=='head'else 0.
            k["q"]=quaternion(a[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)@np.linalg.inv(parent[:3,:3]))
        if n.startswith('thigh')and sit:
            sign=1 if n[-1]=='F'else -1
            origin=(local_matrix(k)@parent)[3,:3]
            brace(b,bind,origin,np.array([(1.-u)*sign*1.15,5.955,sign*(6.12+.42*u)]),goals,sign*.087)
        if n.startswith('upper'):
            side=n[-1];sign=1 if side=='F'else -1
            origin=(local_matrix(k)@parent)[3,:3]
            if sit:
                pos=origin+np.array([8.+5.5*u,-25.7,sign*(1.-7.*u)])
                rots[side]=basis(False,side,284.)
            else:pos,rots[side]=grip(side,f)
            hands(b,bind,origin,pos,goals)
        if n in goals:k['q']=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if sit and n.startswith("foot"):
            k['q']=quaternion(b["bind"][:3,:3]@np.linalg.inv(parent[:3,:3]))
        if n.startswith(('hand',)+FINGERS):
            s=n[-1]if n.startswith('hand')else n[-2]
            r=rots[s]
            if n.startswith(FINGERS):
                curl=.092 if n.startswith(('ring','little'))else .067 if n.startswith('thumb')else .048
                r=matrix(X,(-1. if s=='N'else 1.)*curl*int(n[-1]))@r
            k['q']=quaternion(b['bind'][:3,:3]@r@np.linalg.inv(parent[:3,:3]))
        world[b['id']]=local_matrix(k)@parent
        yield k


DESIGNS={"flag":flag,"bank":shore,"tent":shelter,"blade":blade,"stone":stone}
def files():return ['sorrow_'+k+'.'+e for k in DESIGNS for e in ('mdl','pm')]+['sorrow_camp.mot']


def build(root):
    for k,d in DESIGNS.items():save(root,'sorrow_'+k,precise(d()))
    parts=rig('native_chara/town');rows=[[]for _ in parts]
    for sit in (False,True):
        for f in range(111):
            for tr,k in zip(rows,scene(parts,f,sit)):
                if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
                tr.append(k)
    (root/'sorrow_camp.mot').write_bytes(motion_bytes(parts,rows))


if __name__=='__main__':build(PROJECT/'resource/native_environment')
