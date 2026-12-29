"""Small, map-local meshes. The old pot events still own both inspection points."""
from math import cos, sin, tau
import numpy as np


class Shape:
    def __init__(self):
        self.xyz=[]
        self.normals=[]
        self.colors=[]
        self.faces=[]

    def vert(self,point,normal,color):
        self.xyz.append(point)
        self.normals.append(normal)
        self.colors.append((*color,1.))

    def quad(self,a,b,c,d):
        self.faces.extend((a,b,c,c,b,d))

    def round(self,center,radii,color):
        n=len(self.xyz)
        for j in range(11):
            t=j*tau/20
            for i in range(20):
                a=i*tau/20
                d=np.array([sin(t)*cos(a),cos(t),sin(t)*sin(a)])
                normal=d/radii
                self.vert(center+d*radii,normal/np.linalg.norm(normal),color)
                if j:
                    x=n+(j-1)*20+i
                    y=n+(j-1)*20+(i+1)%20
                    self.quad(x,y,x+20,y+20)

    def save(self,root,name):
        import cave_mouths as mesh
        points=np.array(self.xyz)
        bounds=mesh.write_mdl(name,points,np.array(self.normals),np.zeros((len(points),2)),
                              np.array(self.colors),[self.faces])
        mesh.write_pm(name,name,bounds,[(name,"cm_white.png",0xffffff,.88,0,False)])
        for ext in (".mdl",".pm"):
            path=root/(name+ext)
            data=mesh.MADE[path.name]
            if not path.exists() or path.read_bytes()!=data:
                path.write_bytes(data)


def bark():
    pot=Shape()
    # An iron pot beside the two clay jars. The inner surface sits high
    # enough for the scraps to remain visible from the field camera.
    profile=[(.175,0.,.057),(.283,.073,.082),(.329,.22,.056),(.31,.31,.085),
             (.323,.334,.162),(.297,.347,.197),(.28,.321,.08),(.258,.238,.044),(.0,.238,.036)]
    for i in range(33):
        a=i*tau/32
        for j,(r,h,t) in enumerate(profile):
            n=len(pot.xyz)
            nr=1 if j<4 else 0 if j in (4,5,8) else -1
            pot.vert((r*cos(a),h,r*sin(a)),(nr*cos(a),int(not nr),nr*sin(a)),(t,t*.9,t*.82))
            if i and j: pot.quad(n-10,n-9,n-1,n)
    for sign in (-1,1):
        pot.round((.33*sign,.215,0.),(.07,.045,.065),(.092,.08,.055))
    for i in range(10):
        a=i*2.37
        for j in range(8):
            t=j/7.-.5
            x=.32*t
            z=.032*sin(t*5.)+.055*(i%5-2)
            y=.245+.006*i+.029*(1.-cos(5.*t))
            n=len(pot.xyz)
            for r in (-.022,.022):
                pot.vert((x*cos(a)-(z+r)*sin(a),y,x*sin(a)+(z+r)*cos(a)),(0,1,0),
                         (.52+i%3*.16,.224+.034*i,.09))
            if j: pot.quad(n-2,n-1,n,n+1)
    return pot


def prints():
    trail=Shape()
    # Rounded heel, three toe pads and tapering tips in an alternating gait.
    path=[(-2.07,3.47),(-2.38,2.93),(-2.29,2.28),(-2.1,1.7),(-1.67,1.32),
          (-1.18,.89),(-.71,.64),(-.13,.39),(.52,.44),(1.16,.63),(1.72,1.04),
          (2.42,1.29),(3.1,1.46),(3.85,1.18),(4.64,.93),(5.44,.92),(6.23,1.24)]
    for j,(x,z) in enumerate(path[:-1]):
        dx,dz=path[j+1][0]-x,path[j+1][1]-z
        norm=(dx*dx+dz*dz)**.5
        u,v=dx/norm,dz/norm
        def point(f,w):
            w+=.092*(-1 if j%2 else 1)
            return (x+u*f-v*w,.0,z+v*f+u*w)
        color=(.145,.088,.052)
        trail.round(point(0.,0.),(.083,.009,.081),color)
        for i in (-1,0,1):
            a=.128-.029*abs(i)
            trail.round(point(a,i*.083),(.043,.008,.042),color)
            n=len(trail.xyz)
            for f,w in ((a+.042,i*.091+.024),(a+.153,i*.134),(a+.042,i*.091-.024)):
                trail.vert(point(f,w),(0,1,0),color)
            trail.faces.extend((n,n+2,n+1))
    return trail


def carving():
    fish=Shape()
    fish.round((0,0,0),(.234,.111,.064),(.65,.29,.084))
    for sign in (-1,1):
        fish.round((-.221,sign*.044,0),(.08,.079,.029),(.46,.164,.048))
        fish.round((.13,.028,sign*.052),(.021,.021,.013),(.031,.019,.011))
        fish.round((-.036,-.015,sign*.058),(.09,.046,.021),(.88,.408,.125))
    fish.round((-.04,.104,0),(.115,.047,.024),(.56,.203,.059))
    return fish


def write_props(project):
    root=project/"resource/native_environment"
    for key,build in (("bark",bark),("marks",prints),("fish",carving)):
        build().save(root,"quarry_"+key)
