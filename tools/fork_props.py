"""Plum-wood hay fork, wrapped socket and three forged tines. Beeswax ear stop."""
from math import pi,sin,cos
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import precise,plane
from fallen_maps_props import line
from ram_art import ring

def fork():
    shape=Mesh()
    ash=(139,83,45)
    iron=(68,74,83)
    fibre=(209,170,100)
    line(shape,(-.646,.0,.0),(.466,.0,.0),.016,ash)
    for i in range(9):
        pos=i*(2.*pi/9)
        p=.015*sin(pos)
        q=.015*cos(pos)
        line(shape,(-.631,p,q),(.379,p,q),.0021,(177,124,65) if i%2 else (104,64,36))
    line(shape,(.368,.0,.0),(.564,.0,.0),.020,iron)
    for i in range(13):
        ring(shape,(.355+.009*i,.0,.0),0,.0208,.0051,fibre if i%3 else (125,86,44),13)
    for i in (-1,0,1):
        path=[(.493,.0,.0),(.522,.051*i,.0),(.555,.094*i,.003),(.604,.104*i,.005),
              (.726,.109*i,.022),(.796,.113*i,.037),(.834,.115*i,.05)]
        for j,(a,b) in enumerate(zip(path,path[1:])):
            line(shape,a,b,[.015,.014,.013,.011,.0085,.0052][j],iron)
            line(shape,(a[0],a[1],a[2]-.009),(b[0],b[1],b[2]-.009),.0014,(212,206,196))
    for pos in (.379,.471):ring(shape,(pos,.0,.0),0,.021,.003,(188,148,73),12)
    return shape

def wax():
    g=Mesh()
    rings=[]
    for y,r in ((-.016,.004),(-.010,.016),(.0,.019),(.010,.017),(.015,.006)):
        rings.append([(r*cos(pi*i/7.),y,r*sin(pi*i/7.))for i in range(14)])
    for j,band in enumerate(zip(rings,rings[1:])):
        a,b=band
        for i in range(len(a)):
            k=(i+1)%len(a)
            plane(g,[a[i],b[i],b[k],a[k]],(231,178+11*j,98+9*j))
    plane(g,rings[0],(203,137,69))
    plane(g,rings[-1][::-1],(242,208,144))
    return g

def build(root):
    for n,fn in (("hayfork",fork),("earwax",wax)):
        save(root,"court_jade_"+n,precise(fn()))

if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
