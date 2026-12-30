"""A winter camellia, a writing table and a brush for the inner garden."""
from math import pi,cos,sin
from random import Random
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from lion_wood import lathe
from payroll_props import precise

X,Y,Z=np.eye(3)
BARK=(92,51,36)
LACQUER=(89,32,29)
HONEY=(191,131,57)
STRAW=(240,206,127)
LEAF=(37,96,57)

def normal(axis):
    return axis/np.linalg.norm(axis)

def tint(t,k):
    return tuple(min(255,int(n*k))for n in t)

def frame(n):
    n=normal(n)
    a=normal(np.cross(n,Z if abs(n[2])<.89 else X))
    return n,a,np.cross(n,a)

def face(g,a,b,c,two,col):
    g.tris('ink',list(map(tuple,(a,b,c))),[(0,1,2)],[(0.,0.),(1.,0.),(1.,1.)],col)
    if two:face(g,c,b,a,False,tint(col,.84))

def shoot(g,a,b,r,s,col,sides=7):
    n,x,z=frame(b-a)
    pts=[x*cos(i*2*pi/sides)+z*sin(i*2*pi/sides)for i in range(sides)]
    for i,u in enumerate(pts):
        v=pts[i-1]
        face(g,a+r*v,a+r*u,b+s*u,False,col)
        face(g,a+r*v,b+s*u,b+s*v,False,col)
        face(g,b,b+s*v,b+s*u,False,col)
        face(g,a,a+r*u,a+r*v,False,col)

def leaf(g,a,b,c):
    n,x,z=frame(b-a)
    lateral=normal(np.cross(Y,n))
    up=normal(np.cross(n,lateral))
    arc=[]
    for t in (0.,.25,.55,.81,1.):
        p=a+t*(b-a)+up*(.014*sin(t*pi))
        if t in (0.,1.):arc.append([p,p,p])
        else:
            v=sin(t*pi)
            arc.append([p+.022*v*lateral,p+up*.007*v,p-.022*v*lateral])
    for r,(l,h)in enumerate(zip(arc,arc[1:])):
        for i in range(2):
            k=tint(c,1+.19*i+.04*r)
            if r:face(g,l[i],l[i+1],h[i],True,k)
            if r<3:face(g,h[i],l[i+1],h[i+1],True,k)
        shoot(g,l[1],h[1],.00089,.00067,(143,164,78),4)

def bloom(g,o,facing,size,rng):
    axis,u,v=frame(facing)
    for layer in range(3):
        count=(9,8,6)[layer]
        k=(1.,.811,.555)[layer]
        for i in range(count):
            theta=i*2*pi/count+layer*1.05
            a=u*cos(theta)+v*sin(theta)
            b=-u*sin(theta)+v*cos(theta)
            bend=rng.uniform(.89,1.06)
            last=None
            for j in range(5):
                line=[]
                s=j*.25
                for h in range(5):
                    r=(h-2)*.5
                    l=(.047*k*s*(1.-.118*r*r)+.002)*a
                    across=r*.022*(.2+.8*sin(s*2.14))*k*b
                    cup=(.012*layer+s*(.009+.014*layer)+.011*sin(2.36*s)+.005*r*r*s)*axis
                    line.append(o+size*bend*(l+across+cup))
                if j:
                    col=tint((255,251,237),.752+.064*j-.018*layer)
                    for h in range(4):
                        face(g,last[h],line[h],line[h+1],True,col)
                        face(g,last[h],line[h+1],last[h+1],True,col)
                last=line
    for i in range(11):
        p=o+size*(.024*axis+.0055*(cos(2.4*i)*u+sin(2.4*i)*v))
        q=p+axis*size*(.025+.004*cos(2.*i))
        shoot(g,p,q,.00083*size,.00068*size,(255,225,111),4)
        shoot(g,q,q+.004*axis,.002*size,.001*size,(246,170,33),5)

def garden():
    g=Mesh()
    glaze=(41,83,94)
    lathe(g,[(0,0),(.113,0),(.114,.024),(.128,.027),(.166,.185),(.173,.191),
             (.175,.209),(.167,.211),(.154,.203),(.153,.186),(0,.186)],
          [glaze,tint(glaze,.75),HONEY,(65,108,113),HONEY,glaze,(134,158,142),glaze,glaze,(61,45,36)],24)
    rng=Random(70)
    o=Y*.185
    joint=o+Y*.171-X*.036
    shoot(g,o,joint,.019,.016,BARK,10)
    buds=[(-.146,.557,-.092),(.043,.682,-.124),(.108,.527,.034),(-.013,.456,-.147),
          (-.086,.782,.007),(-.12,.645,.098),(.136,.738,-.013)]
    for j,t in enumerate(buds):
        t=np.array(t)
        elbow=.47*joint+.53*t+X*.039*sin(j*2.8)
        shoot(g,joint,elbow,.011,.007,BARK)
        shoot(g,elbow,t,.007,.004,BARK)
        for i in range(9):
            y=i/10.
            p=elbow*(1.-y)+t*y
            h=i*2.39996+1.4*j
            w=X*cos(h)+Z*sin(h)
            leaf(g,p,p+w*rng.uniform(.061,.101)+Y*rng.uniform(-.03,.046),tint(LEAF,rng.uniform(.77,1.18)))
        bloom(g,t,np.array([.47*cos(j*2.),.42+.36*sin(j*2.),-.87]),.92 if j%3 else 1.1,rng)
    return g

def table():
    g=Mesh()
    for z in (-.286,.286):
        g.box('ink',-.095,.095,0.,.314,z-.012,z+.012,col=LACQUER,faces='nsewtb')
        g.box('ink',-.162,.162,0.,.028,z-.023,z+.023,col=BARK,faces='nsewtb')
        g.box('ink',-.114,.114,.145,.158,z-.016,z+.016,col=HONEY,faces='nsewtb')
    g.box('ink',-.018,.018,.221,.266,-.291,.291,col=BARK,faces='nsewtb')
    for lo,hi,col in ((.293,.308,LACQUER),(.308,.312,HONEY),(.312,.320,(145,68,44))):
        g.box('ink',-.3,.3,lo,hi,-.325,.325,col=col,faces='nsewtb')
    # A separate slip of paper lies on Haruki's side.
    g.box('ink',-.261,-.095,.32,.322,-.148,.076,col=(244,227,183),faces='nsewtb')
    for z in (-.138,.066):
        g.box('ink',-.253,-.102,.322,.32224,z-.0008,z+.0008,col=(162,122,85),faces='t')
    for x in (-.253,-.102):
        g.box('ink',x-.0008,x+.0008,.322,.32224,-.138,.066,col=(162,122,85),faces='t')
    return g

def bottle():
    g=Mesh()
    lathe(g,[(0,0),(.032,0),(.038,.017),(.032,.047),(.017,.056),(.015,.065),
        (.012,.065),(.012,.052),(0,.052)],[(45,39,49),(76,65,79),(56,50,56),HONEY,(46,34,45),
        HONEY,(62,43,36),(21,15,23)],16)
    return g

def brush():
    g=Mesh()
    lathe(g,[(0,0),(.00144,.006),(.0038,.017),(.0048,.032),(.0048,.039),(.0044,.045),
             (.0042,.167),(.0046,.17),(.0043,.176),(0,.178)],
          [(14,13,22),(28,24,27),(183,165,113),LACQUER,HONEY,STRAW,HONEY,LACQUER,HONEY],12)
    return g

def mark():
    g=Mesh()
    g.box('ink',-.0011,.0011,0.,.0004,0.,1.,col=(35,28,31),faces='nsewtb')
    return g

ART=dict(camellia=garden,table=table,bottle=bottle,brush=brush,mark=mark)

def build(root):
    for name,fn in ART.items():save(root,'phoenix_shade_'+name,precise(fn()))
if __name__=='__main__':build(PROJECT/'resource/native_environment')
