"""The old breach, the tree ram, burned harness and the scouts' light."""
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

TAU=2.*pi
SMOKE=(51,44,44)
METAL=(83,81,83)
RIM=(168,161,146)
DARK=(58,33,22)
WOOD=(116,71,39)
RIND=(87,58,46)
GRAIN=(179,125,72)
ROPE=(192,147,83)
WIRE=(125,96,69)
GOLD=(229,183,82)
GILT=(253,223,151)
LACQUER=(62,65,83)
INDIGO=(27,37,62)
CRIMSON=(156,25,20)
JUTE=(196,155,100)


def ring(g,o,axis,r,w,c,n=18,flatten=1.):
    u=(axis+1)%3
    v=(axis+2)%3
    def pt(i):
        p=list(o)
        p[u]+=r*cos(TAU*i/n)
        p[v]+=r*sin(TAU*i/n)*flatten
        return p
    for i in range(n):
        line(g,pt(i),pt(i+1),w,c)


def ram():
    g=Mesh()
    # Bark, exposed sapwood, growth rings and cut branches on a single trunk.
    def pt(k,t,r=.215):
        a=TAU*k/24
        b=r*(1.+.028*cos(6*a)+.012*sin(3*a)+.018*sin(k+6*t))*(1.+.04*t)
        return (-1.724+t*3.73,.969+b*sin(a)+.038*t*t,b*cos(a)+.029*sin(t*pi))
    for k in range(24):
        for j in range(9):
            tint=(DARK,WOOD,RIND,WOOD,RIND,DARK,GRAIN,RIND)[k%8]
            g.quad("ink",[pt(k,j/9),pt(k,(j+1)/9),pt(k+1,(j+1)/9),pt(k+1,j/9)],col=tint)
    for t in (0.,1.):
        x,y,z=pt(0,t,0.)
        line(g,(x-.003,y,z),(x+.003,y,z),.214,GRAIN)
        for j in range(5):
            ring(g,(x+.003*(2*t-1.),y+.014,z),0,.016+.043*j,.0037,WOOD)
    for i in range(3):
        x=.125+.675*i
        z=.135*(2*(i%2)-1)
        line(g,(x,.983,z),(x+.196,1.20,z*1.75),.065,RIND)
        line(g,(x+.196,1.20,z*1.75),(x+.198,1.203,z*1.76),.057,GRAIN)
    for x in (-1.71,-1.392,-1.21):
        line(g,(x-.034,.972,0.),(x+.034,.972,0.),.234,METAL)
        ring(g,(x-.031,.972,0.),0,.230,.008,RIM,22)
        for j in range(12):
            c,s=cos(TAU*j/12),sin(TAU*j/12)
            line(g,(x,.972+.226*c,.226*s),(x,.972+.249*c,.249*s),.019,SMOKE)
    for x in (-.79,1.08):
        line(g,(x,.314,-.721),(x,.314,.721),.051,SMOKE)
        box(g,x,.619,0.,.213,.172,1.03,WOOD)
        for d in (-1.,1.):
            box(g,x,.441,.317*d,.194,.306,.094,WOOD)
            line(g,(x-.20,.599,.3*d),(x,.936,.231*d),.052,WOOD)
            line(g,(x+.20,.599,.3*d),(x,.936,.231*d),.052,WOOD)
            for j in range(3):
                u=x+.036*(j-1)
                line(g,(u,.584,.391*d),(u,1.148,.166*d),.017,JUTE)
                line(g,(u,1.148,.166*d),(u,1.223,0.),.017,JUTE)
        for d in (-1.,1.):
            box(g,-.014,.533,.411*d,2.61,.129,.154,DARK)
    return g


def wheel():
    g=Mesh()
    for j in range(10):
        a=TAU*j/10
        c,s=cos(a),sin(a)
        line(g,(0.,0.,0.),(.275*c,.275*s,0.),.019,GRAIN)
    for z in (-.025,.025):
        ring(g,(0.,0.,z),2,.261,.042,WOOD,24)
    ring(g,(0.,0.,0.),2,.287,.027,METAL,24)
    line(g,(0.,0.,-.101),(0.,0.,.101),.077,GRAIN)
    for d in (-1.,1.):
        line(g,(0.,0.,.095*d),(0.,0.,.115*d),.048,SMOKE)
    return g


def timbers():
    g=Mesh()
    for d in (-1.,1.):
        for i,h in enumerate((.36,.92,1.371,1.58)):
            z=d*(.584+i*.226)
            x=-.17 if i<2 else .016
            line(g,(0.,0.,z),(x,h,z),.124,WOOD if i%2 else RIND)
            for j in range(5):
                a=j*TAU/5.
                line(g,(x+.079*cos(a),h-.035,z+.079*sin(a)),
                     (x+.131*cos(a),h+.089+.027*(j%3),z+.101*sin(a)),.034,GRAIN)
            if i>1:
                for j in range(3):
                    ring(g,(x,1.063+.036*j,z),1,.124,.017,ROPE)
        line(g,(-.123,1.077,1.44*d),(-.152,.95,.949*d),.087,DARK)
        line(g,(-.152,.087,.362*d),(.724,.092,.943*d),.088,WOOD)
        line(g,(.286,.023,.29*d),(.187,.038,.699*d),.022,GRAIN)
    return g


def flame(blue=False):
    g=Mesh()
    for k in range(7):
        u,v=cos(k*TAU/7.),sin(k*TAU/7.)
        x,z=.065*u,.065*v
        a,b,c=((31,72,209),(53,182,255),(208,250,255))if blue else ((201,43,6),(255,147,13),(255,242,120))
        for j,tint in enumerate((a,b,c)):
            r=.083-.016*j
            h=(.38-.062*j)*(.69+.31*cos(k*1.91))
            for i in range(5):
                t=i/5.
                line(g,(x+r*t,h*t,z),(x+r*(t+.2),h*(t+.2),z),r*(.91-.80*t),tint)
    return g


def flare():
    g=flame(True)
    for j in range(16):
        u,v=cos(TAU*j/16),sin(TAU*j/16)
        a=.37 if j%2 else .663
        line(g,(0.,.135,0.),(0.,.135+a*u,v*a),.012,(121,201,255))
        line(g,(0.,.135+a*u,v*a),(0.,.135+(a+.062)*u,v*(a+.062)),.009,(211,252,255))
    return g


def jar():
    g=Mesh()
    line(g,(0.,.031,0.),(0.,.225,0.),.108,WOOD)
    for y in (.042,.188):
        ring(g,(0.,y,0.),1,.109,.009,METAL)
    line(g,(0.,.225,0.),(0.,.23,0.),.101,(81,146,169))
    for s in (-1.,1.):
        line(g,(0.,.19,s*.115),(0.,.313,s*.115),.011,SMOKE)
    line(g,(0.,.313,-.11),(0.,.313,.11),.015,GRAIN)
    return g


def blade():
    g=Mesh()
    line(g,(-.165,0.,0.),(.167,0.,0.),.017,INDIGO)
    for i in range(11):
        x=-.144+.03*i
        ring(g,(x,0.,0.),0,.016,.0035,GRAIN,9)
    line(g,(.151,0.,0.),(.172,0.,0.),.065,SMOKE)
    ring(g,(.173,0.,0.),0,.064,.004,GOLD)
    for j in range(15):
        t=j/15.
        x=.172+.709*t
        y=.047*t*t
        line(g,(x,y,0.),(x+.048,.047*(t+1/15.)**2,0.),.018*(1.-.48*t),RIM)
        line(g,(x,y-.015,0.),(x+.048,.047*(t+1/15.)**2-.015,0.),.0046,(224,241,249))
    return g


def gorget():
    g=Mesh()
    for j in range(4):
        ring(g,(0.,j*.027,0.),1,.247,.023,SMOKE if j in (0,3)else METAL)
    for i in range(10):
        x,z=cos(TAU*i/10),sin(TAU*i/10)
        line(g,(x*.248,.041,z*.248),(x*.28,.041,z*.28),.021,RIM)
    return g


def shell():
    g=Mesh()
    # Empty overlapping kozane with a visible hollow at both ends.
    for k in range(16):
        a=k*TAU/16
        b=(k+1)*TAU/16
        def corner(r,theta,y):return (.72*r*cos(theta),y,r*sin(theta))
        for j in range(8):
            t=j/8.
            y=.019+.059*j
            r=.228+.072*t*t+.045*cos(5.6*t)
            for v,c in ((r,LACQUER),(r-.022,INDIGO)):
                pts=[corner(v,a,y),corner(v,b,y),corner(v+.006,b,y+.061),corner(v+.006,a,y+.061)]
                g.quad("ink",pts,col=c)
                g.quad("ink",pts[::-1],col=c)
            line(g,corner(r,a,y+.043),corner(r,b,y+.043),.007,GOLD if j in (2,7)else CRIMSON)
            line(g,corner(r,a,y),corner(r+.007,a,y+.06),.006,GILT)
            if j in (0,7):
                h=y if not j else y+.058
                line(g,corner(r-.012,a,h),corner(r-.012,b,h),.016,GOLD)
        # Keep the five hanging plates against the contour of the cuirass.
        # The gaps at the hips leave clearance for the rider's arms.
        if k in (3,4,11,12):continue
        for j in range(5):
            y=.002+.0105*j
            radius=.292-.0035*j
            pa=corner(radius,a+.022,y);pb=corner(radius,b-.022,y)
            pc=corner(radius-.005,b-.022,y+.018);pd=corner(radius-.005,a+.022,y+.018)
            g.quad("ink",[pa,pb,pc,pd],col=INDIGO)
            g.quad("ink",[pd,pc,pb,pa],col=INDIGO)
            line(g,pa,pb,.003,GOLD if not j else CRIMSON)
    return g


def helm():
    g=Mesh()
    for i in range(9):
        y=.022*i+.012
        line(g,(0.,y-.011,0.),(0.,y+.014,0.),.157*cos(i*pi/19.),LACQUER)
    for i in range(5):
        ring(g,(0.,.015+.017*i,0.),1,.175-.006*i,.012,GOLD if i==4 else CRIMSON)
    for s in (-1.,1.):
        line(g,(.139,.071,.012*s),(.189,.22,.161*s),.019,GOLD)
        line(g,(.189,.22,.161*s),(.172,.262,.157*s),.012,GILT)
    return g


FORMS={"wheel":wheel,"ram":ram,"wood":timbers,"fire":flame,"star":flare,"jar":jar,
       "edge":blade,"collar":gorget,"plates":shell,"helm":helm}


def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for i in range(60*8):
        shot,step=divmod(i,60)
        t=smooth(step,2,55)
        pulse=sin(pi*t)
        bend,turn=0.,0.
        wrist=lambda s:(8.,61.+.8*pulse,s*14.)
        if shot==0:
            # Guard the opening with her whole arm, palm outward.
            bend=.124*t
            turn=-.218*pulse
            wrist=lambda s:(16.+14.*t,64.+14.*t,14.-5.*t)if s>0 else(7.,58.+14.*t,-15.-21.*t)
        if shot==1:
            # The pail is held by a real crossbar between Sayo's two hands.
            bend=.251-.167*t
            turn=.321*t
            wrist=lambda s:(21.+6.*t,58.+25.*t,5.*s)
        if shot in (2,3,4):
            # Lift the edge, sweep to the front and hold the low finish.
            n=1. if shot==4 else smooth(step,15,36) if shot==3 else 0.
            u=1. if shot!=2 else t
            bend=.236*n-.058*u
            turn=.171*(1.-u)
            a=1.091*u-1.64*n
            wrist=lambda s:(18.+2.*u+11.*sin(n*3.14159)+5.7*s*cos(a),
                            69.+25.*u-32.*n+5.7*s*sin(a),3.4*s)
        if shot==5:
            # The hands return to her sides as she bows to the empty armour.
            bend=.385*t
            wrist=lambda s:(12.+9.*t,60.-6.*t,14.*s)
        if shot==6:
            turn=.537*t
            wrist=lambda s:(10.-8.*t,61.+34.*t,s*14.)if s>0 else (14.,66.,s*16.)
        if shot==7:
            turn=-.287*pulse
            bend=.128*pulse
            wrist=lambda s:(18.+17.*pulse,74.+7.*pulse,7.)if s>0 else(9.,61.,-14.)
        world,out={},{}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            if name in ("spine","head"):
                r=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),-bend*(.33 if name=="head"else .67))
                if name=="head":r=r@matrix(np.array([0.,1.,0.]),turn)
                key["q"]=quaternion(r@np.linalg.inv(p[:3,:3])/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                side=1. if name[-1]=="F"else -1.
                origin=(local_matrix(key)@p)[3,:3]
                hands(b,named,origin,np.array(wrist(side)),out)
            if name in out:key["q"]=quaternion((out[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)


def build(root):
    for tag,fn in FORMS.items():
        save(root,"ram_road_"+tag,precise(fn()))
    write(root/"ram_road.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
