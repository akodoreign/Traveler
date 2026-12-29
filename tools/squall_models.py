"""The white junk, foam, storm serpent and first glimpse of the beach."""
from math import sin,cos,pi
from random import Random
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import line
from payroll_props import box, plane, precise

SEA=(41,86,94)
SALT=(182,216,219)
MIST=(135,186,191)
FROTH=(223,239,236)
DARK=(22,36,44)
BRASS=(196,158,69)
IRON=(48,57,73)
BLOOD=(146,41,44)
CANVAS=(238,230,200)
PLANK=(154,101,58)
BOARD=(103,66,48)
TAU=pi*2


def panel(g,points,color):
    p=[tuple(float(a) for a in x)for x in points]
    plane(g,p,color)
    plane(g,p[::-1],color)


def arc(g,ring,n,m,palette):
    for j in range(n):
        for i in range(m):
            panel(g,[ring(j,i),ring(j,i+1),ring(j+1,i+1),ring(j+1,i)],palette(j,i))


def coil():
    # A section of a moving arc, with smaller bands crossing the back at
    # right angles to the spine. The bottom two metres stay underwater.
    g=Mesh()
    def dorsal(t):
        a=pi*(1.154*t-.077)
        center=np.array([-2.153*cos(a),2.902*sin(a)-.954,.13*sin(2.*a)])
        across=np.array([-cos(a),sin(a),0.])
        lateral=np.array([0.,0.,1.])
        return center,across,lateral
    def ring(j,i):
        t=j/48
        c,u,v=dorsal(t)
        a=TAU*(i+.11*sin(pi*j*.5))/24
        r=.391+.044*cos(4.*t)+.008*sin(3.*j)
        return c+r*(u*cos(a)+v*sin(a))
    def tone(j,i):
        if 9<=i<=15:return (146,151,122) if j%2 else (98,121,103)
        if j%9<2:return (54,128,128) if i%2 else (98,159,151)
        if i in (5,6,7,16,17,18):return (39,104,110) if j%2 else (50,122,133)
        return SEA if (i+j)%3 else (45,99,103)
    arc(g,ring,48,24,tone)
    for j in range(3,46,2):
        c,u,v=dorsal(j/48)
        h=.177+.035*sin(j)
        a=c+.381*u-.054*v
        b=c+.381*u+.054*v
        d=c+(.48+h)*u+np.array([-.14,0.,0.])
        f=ring(j+2,0)
        panel(g,[a,d,f,b],(61,121,119))
        panel(g,[d,a,b,f],(88,137,125))
        line(g,a,d,.011,(158,186,145))
    return g


def eye():
    g=Mesh()
    def ring(j,i):
        a=j*pi/16
        b=i*TAU/24
        return .507*sin(a)*cos(b),.275*cos(a)-.076,.333*sin(a)*sin(b)
    arc(g,ring,16,24,lambda j,i:SEA if (i+j)%4 else (85,135,133))
    # The single amber eye is only just above water before the wake takes it.
    for side in (-1,1):
        for d,w,h,c in ((.314,.154,.083,DARK),(.332,.132,.068,BRASS),(.35,.021,.053,DARK)):
            def iris(j,i):
                a=i*TAU/18
                return .012+w*cos(a)*(j+.006),h*sin(a)*(j+.006)-.034,d*side+.003*side*(1-j)
            arc(g,iris,1,18,lambda j,i:c)
        line(g,(-.051,-.004,.352*side),(-.041,.012,.352*side),.012,FROTH)
        line(g,(-.205,.021,.306*side),(.176,.066,.281*side),.027,(99,142,129))
    return g


def foam():
    g=Mesh()
    r=Random(224)
    for k in range(6):
        for i in range(41):
            if r.random()>.71:continue
            a=i*TAU/41.
            b=a+r.uniform(.031,.23)
            d=.517+.171*k+r.uniform(-.044,.038)
            w=r.uniform(.034,.126)
            h=.014+r.uniform(.003,.034)
            def p(t,f):return (1.462*cos(t)*f,h+.031*sin(3*t+k),.677*sin(t)*f)
            panel(g,[p(a,d),p(b,d),p(b,d+w),p(a,d+w)],r.choice((SALT,MIST,FROTH)))
    return g


def spume():
    g=Mesh()
    r=Random(120)
    for i in range(103):
        x=r.uniform(-1.347,1.347)
        z=r.uniform(-.342,.342)
        h=r.uniform(.135,.764)*(1.-.363*abs(x))
        d=r.uniform(.034,.254)
        w=r.uniform(.016,.073)
        panel(g,[(x-w,-.051,z),(x+w,0.,z),(x+.55*w,h,z+d),(x-.45*w,h*.84,z+d-.016)],
              r.choice((SALT,FROTH,MIST)))
        if i%2:
            line(g,(x+.04,h+.041,z+d),(x+.035,h+.10,z+d+.018),.014,FROTH)
    return g


def ship():
    g=Mesh()
    points=[(-3.98,.04,1.503),(-3.344,.827,1.255),(-2.373,.996,1.145),
            (1.903,.995,1.145),(2.682,.831,1.145),(3.828,.08,1.533)]
    for (x,w,h),(X,W,H) in zip(points,points[1:]):
        panel(g,[(x,h,-w),(x,h,w),(X,H,W),(X,H,-W)],PLANK)
        for s in (-1,1):
            def p(t,k):
                f=k/8.
                return (x+(X-x)*t,-.439*(1.-f)+(h+(H-h)*t)*f,
                        s*(w+(W-w)*t)*(.46+.54*f))
            for j in range(8):
                panel(g,[p(0.,j),p(1.,j),p(1.,j+1),p(0.,j+1)],
                      BOARD if j<3 else (182,167,141) if j%3 else CANVAS)
                line(g,p(0.,j+1),p(1.,j+1),.011,IRON)
            for t in (.0,.333,.666):
                a,b,c=p(t,8)
                line(g,(a,b,c),(a,b+.278,c),.037,BOARD)
            for y in (.0,.291):
                line(g,(x,h+y,s*w),(X,H+y,s*W),.045,BLOOD)
    for x,y,width in ((-1.453,3.43,1.08),(.72,4.82,1.346)):
        line(g,(x,1.,0.),(x,y+.938,0.),.071,BOARD)
        for j in range(9):
            def p(k,i):
                return (x+(k-.265)*width,1.494+(y-.924)*i/9.+k*.161,
                        k*.384+.341*sin(i*.338))
            panel(g,[p(-1.,j),p(1.,j),p(1.,j+1),p(-1.,j+1)],
                  CANVAS if j!=1 else (180,159,123))
            line(g,p(-1.101,j),p(1.101,j),.021,BOARD)
        line(g,p(-1.101,9),p(1.101,9),.028,DARK)
        line(g,(x,1.103,0.),p(-1.,9),.016,IRON)
        line(g,(x,1.103,0.),p(1.,9),.016,IRON)
        line(g,(x,1.15,-.87),(x,y+.95,0.),.009,IRON)
        panel(g,[(x,y+.889,0.),(x-.821,y+.882,.214),(x-.747,y+.555,.164),(x,y+.497,0.)],BLOOD)
    box(g,-2.613,1.518,0.,1.10,.619,1.298,PLANK)
    box(g,-2.613,1.895,0.,1.32,.15,1.543,IRON)
    for x in (-3.033,-2.646,-2.258):
        box(g,x,1.547,.656,.223,.289,.027,BRASS)
    return g


def sand():
    g=Mesh()
    r=Random(177)
    rings=((.01,.416),(.37,.527),(.5,.392),(.702,.176),(.781,.147),(.949,.089),
           (.995,.054),(1.003,.038),(1.025,-.107))
    coast=(215,199,153)
    def dune(j,i):
        a=TAU*i/64.
        s,y=rings[j]
        v=.945+.146*sin(a*3)+.079*sin(a*7)
        return 6.615*s*v*cos(a),y+.027*sin(6.*a+j),1.941*s*v*sin(a)
    arc(g,dune,len(rings)-1,64,lambda j,i:(96,112,68)if j<2 else (FROTH if j==6 else CANVAS if 3<j<6 else coast))
    for i in range(18):
        x=r.uniform(-2.79,2.814)
        z=r.uniform(-.277,.277)
        h=r.uniform(.848,1.983)
        line(g,(x,.215,z),(x+.14,h,z+.103),.055,BOARD)
        for j in range(4):
            s=.088+j*.193
            y=h-j*.248
            if y<.562:break
            def frond(u,v):
                a=v*TAU/9.
                d=s*(u+.009)
                return x+.14+d*cos(a),y+.272-.502*u-.061*sin(5*a),z+.102+d*sin(a)
            arc(g,frond,1,9,lambda k,l:(59+3*l,94+l*3,65))
    return g


FORMS=dict(ship=ship,coil=coil,eye=eye,foam=foam,spume=spume,sand=sand)


def build(root):
    for key,make in FORMS.items():
        save(root,"squall_"+key,precise(make()))


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
