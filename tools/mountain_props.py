"""Storm ropes, a rolled warrant and the Order's coiled wrist ring."""
from math import sin,cos,pi
from court_frames import PROJECT,save
from borders.mesh import Mesh
from payroll_props import precise,plane
from fallen_maps_props import line
from valley_props import ring

def coil():
    g=Mesh()
    rope=(165,115,61)
    light=(224,187,112)
    dark=(121,74,41)
    # The open end hangs lower than the bound shoulder loop.
    for j in range(4):
        def path(u):
            x=(j-1.5)*.023+.015*sin(2*u)
            y=-.212+.316*cos(u)
            z=.211*sin(u)*(.94+.26*cos(u))
            return x,y,z
        for i in range(54):
            a=2*pi*i/54
            b=2*pi*(i+1)/54
            line(g,path(a),path(b),.0112,(light,rope,dark,rope)[(i+j)%4])
    for s in (-1.,1.):
        for j in range(5):
            y=-.122-.013*j
            z=s*(.202-.007*j)
            line(g,(-.061,y,z),(.058,y,z),.0085,(83,47,32) if j%2 else rope)
    cord=[(-.042,-.126,.21),(-.016,-.162,.224),(-.011,-.185,.184),
          (.041,-.257,.183),(.052,-.376,.155),(.026,-.554,.099),(.061,-.641,.105)]
    for a,b in zip(cord,cord[1:]):line(g,a,b,.011,light)
    for i in range(5):line(g,cord[-1],(.048+i*.007,-.672+.003*i,.098+.011*sin(i)),.0026,rope)
    return g

def warrant():
    g=Mesh()
    lacquer=(101,40,27)
    vellum=(239,214,163)
    ink=(53,38,34)
    vermilion=(173,38,31)
    # The upper roll passes through the magistrate's palm.
    for y in (0.,-.371):
        line(g,(-.141,y,.0),(.141,y,.0),.0148,lacquer)
        line(g,(-.104,y,.0),(.104,y,.0),.0194,vellum)
        for x in (-.145,.145):line(g,(x-.008,y,0.),(x+.008,y,0.),.0176,(191,154,62))
    def page(x,y,f=.0):
        return x,y,.015+.009*sin(8.47*y)+f
    for i in range(18):
        y=-i*.0206
        plane(g,[page(x,y+offset) for x,offset in [(-.102,.0),(.102,.0),(.102,-.0206),(-.102,-.0206)]],vellum)
    for j in range(6):
        x=-.076+.0296*j
        for i in range(11 if j>0 else 8):
            y=-.051-i*.022
            if (j*4+i)%9==0:continue
            for k in range(3):
                u=.006*sin(i+j+k)
                v=.0045*cos(i*k)
                a=page(x+u,y-.005*k,.002)
                b=page(x-v,y-.004-.005*k,.002)
                line(g,a,b,.0016,ink)
    for a,b in [((-.073,-.29),(-.024,-.29)),((-.024,-.29),(-.024,-.34)),
                ((-.024,-.34),(-.073,-.34)),((-.073,-.34),(-.073,-.29)),
                ((-.063,-.301),(-.033,-.301)),((-.057,-.302),(-.057,-.334)),
                ((-.063,-.321),(-.034,-.321)),((-.044,-.314),(-.044,-.333))]:
        line(g,page(*a,.002),page(*b,.002),.0028,vermilion)
    return g

def snake():
    g=Mesh()
    jade=(51,114,77)
    gilt=(224,183,91)
    def p(t):
        r=.033+.002*sin(t*pi)
        return -.023+.056*t,r*sin(14.14*t),r*cos(14.14*t)
    for i in range(61):
        a,b=p(i/61),p((i+1)/61)
        line(g,a,b,.003+.004*i/61.,jade if i%3 else gilt)
    line(g,p(1.),(.038,.035,-.009),.0095,jade)
    line(g,(.038,.035,-.009),(.031,.034,-.017),.0053,gilt)
    for x in (.031,.044):
        line(g,(x,.039,-.008),(x,.042,-.008),.0023,(223,82,33))
    return g

def build(root):
    for key,shape in (("coil",coil()),("warrant",warrant()),("serpent",snake())):
        save(root,"court_jade_"+key,precise(shape))

if __name__=="__main__":build(PROJECT/"resource/native_environment")
