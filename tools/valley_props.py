"""Carried standards, tied rice bundles and Hiro's weathered greatsword."""
from math import pi,sin,cos,sqrt
from borders.mesh import Mesh,pm,smdl
from court_frames import PROJECT,TEX,save
from hoshi_roofs import write
from payroll_props import precise,plane
from fallen_maps_props import line
def ring(g,o,axis,r,w,c,n=18):
    # Wound cord sits flush against the wood. A single turned profile keeps
    # the joins continuous and does not close off each short length of twine.
    assert axis==1
    pts=[]
    faces=[]
    for i in range(n):
        a=2*pi*i/n
        for radius,y in ((r-w,-w),(r+.75*w,-.54*w),(r+w,.54*w),(r-w,w)):
            pts.append((o[0]+radius*cos(a),o[1]+y,o[2]+radius*sin(a)))
        for j in range(3):
            u=4*i+j
            v=4*((i+1)%n)+j
            faces.extend(((u,u+1,v),(v,u+1,v+1)))
    g.tris("ink",pts,faces,[(.5,.5)]*len(pts),c)


# The two cloths keep their native clan silk. Family names, in thread along
# the lower selvage, distinguish Iuchi and Soshi from other clan standards.
STITCH={
    "I":("111","010","010","010","111"),
    "U":("101","101","101","101","111"),
    "C":("111","100","100","100","111"),
    "H":("101","101","111","101","101"),
    "S":("111","100","111","001","111"),
    "O":("111","101","101","101","111")
}

def standard(root,house,clan,sgn):
    g=Mesh()
    oak=(112,66,38)
    gilt=(226,172,86)
    thread=(253,218,161)
    line(g,(.0,-.949,.0),(.0,1.439,.0),.0153,oak)
    for i in range(8):
        a=i*pi/4
        x,z=.0149*cos(a),.0149*sin(a)
        line(g,(x,-.91,z),(x,1.428,z),.0019,(149,92,49)if i%3==0 else (83,52,29))
    line(g,(-.049*sgn,1.385,.0),(.676*sgn,1.385,.0),.014,oak)
    for y in (-.939,-.244,.244,1.323,1.365,1.394,1.435,1.462):
        ring(g,(.0,y,.0),1,.021,.006,gilt,16)
    for j in range(24):
        ring(g,(.0,-.22+j*.0191,.0),1,.016,.004,(97,53,38),12)
    # Pin the upper rail and one side. The lower edge falls in shallow folds.
    def corner(u,v,layer=.0):
        stretch=sin(v*pi/2)
        return (sgn*(.042+.575*u+.033*stretch*u),
                1.337-1.15*v-.024*u*stretch,
                -.025+stretch*.039*sin(2.6*pi*u-.84*v)+.019*sin(6*pi*u+.3)*(.3+.6*stretch)-layer)
    for i in range(16):
        for j in range(26):
            uv=[(x/16,y/26)for x,y in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
            for side in (uv,uv[::-1]):
                pts=[corner(*v)for v in side]
                g.quad("clan",pts,[(u if sgn>0 else 1-u,v)for u,v in side],col=(251,250,244))
    for i in range(6):
        p=corner((i+.5)/6,0)
        line(g,p,(p[0],1.389,.0),.007,thread)
    for i in range(5):
        p=corner(0.,(i+.5)/5)
        line(g,p,(.0,p[1],.0),.005,thread)
    for i,letter in enumerate(house.upper()):
        for j,row in enumerate(STITCH[letter]):
            for k,c in enumerate(row):
                if c=="0":continue
                u=(.5+(i*4+k-9)*.031)*sgn+(1 if sgn<0 else 0)
                v=.675+.0155*j
                plane(g,[corner(u+x*.016,v+y*.008,.006)for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]],thread)
    name="court_jade_"+house
    mdl,lo,hi=smdl(precise(g),list(g.parts))
    write(root/(name+".mdl"),mdl)
    tex={"clan":"mini_banner_"+clan+".png","ink":TEX["ink"]}
    write(root/(name+".pm"),pm(name,lo,hi,[(k,.91,tex[k])for k in g.parts]).encode())

def sack():
    # At the rear are two rope loops. Both are held from behind the tied bundle.
    g=Mesh()
    cord=(122,78,31)
    def edge(theta,y):
        r=.86+.14*cos(3*y)
        return (.226*r*sin(theta),y,.136+.081*r*cos(theta))
    # Alternate light and dark woven threads on the actual surface.
    for j in range(51):
        for i in range(32):
            a=.0625*pi*i
            y=-.321+j*(.646/51.)
            pts=[edge(a+x*.0625*pi,y+v*(.646/51.))for x,v in [(0,0),(1,0),(1,1),(0,1)]]
            grain=(i+3*j)%5
            g.quad("ink",pts,[(.5,.5)]*4,
                   (176+24*(j%2)+grain,131+17*(j%2)+5*(i%2),79+6*grain))
    for y in (-.321,.325):
        plane(g,[edge(pi*i/16,y)for i in range(32)],(182,137,83))
    for y in (-.252,-.237,.208,.223):
        for i in range(32):
            line(g,edge(i*pi/16,y),edge((i+1)*pi/16,y),.0085,cord)
    def seam(x,y):
        r=.86+.14*cos(3*y)
        return .138+.081*sqrt(r*r-(x/.226)**2)
    for s in (-1,1):
        for x in (.111,.125):
            for i in range(8):
                h=.646/8; y=-.321+i*h
                line(g,(x*s,y,seam(x,y)),(x*s,y+h,seam(x,y+h)),.0075,cord)
            line(g,(x*s,-.321,.064),(x*s,-.321,seam(x,-.321)),.007,cord)
            line(g,(x*s,.325,.064),(x*s,.325,seam(x,.325)),.007,cord)
        path=[(.115*s,-.13,.09),(.115*s,-.106,.0),(.115*s,.096,.0),(.115*s,.129,.09)]
        for a,b in zip(path,path[1:]):line(g,a,b,.013,cord)
    for i in range(7):
        x=(i-3)*.052
        line(g,(x,.33,.088),(x+.012,.341,.128),.004,cord)
    return g

def nodachi():
    g=Mesh()
    # Long grip, oval tsuba and a nicked blade. The dark rust line follows the spine.
    line(g,(.0,-.23,.0),(.0,.199,.0),.015,(62,41,37))
    for i in range(22):
        y=-.212+i*.0185
        ring(g,(.0,y,.0),1,.015,.005,(116,78,51)if i%2 else (145,111,77),10)
    for y in (-.229,.184,.193,.199,.207):
        ring(g,(.0,y,.0),1,.018,.006,(143,96,47))
    g.box("ink",-.062,.062,.188,.202,-.042,.042,col=(89,62,36))
    ring(g,(.0,.193,.0),1,.062,.007,(176,136,64),24)
    def section(t):
        curve=.083*t*t
        width=.028*(1.-.3*t)*min(1.,11*(1.002-t))
        return [(curve+width*x,.201+1.136*t,z) for x,z in [(-1.,0.),(-.352,-.006),(.78,-.005),(1.,.0),(.79,.005),(-.352,.006)]]
    shades=[(240,235,212),(134,140,138),(91,71,61),(113,93,64),(154,160,158),(218,218,208)]
    for i in range(34):
        a,b=section(i/34),section((i+1)/34)
        for j,color in enumerate(shades):
            n=(j+1)%6
            plane(g,[a[j],a[n],b[n],b[j]],color)
        if i in (1,3,4,5,9,12,14,22,23,25):
            line(g,a[2],b[2],.0024,(124,68,42))
    return g

def build(root):
    standard(root,"iuchi","unicorn",-1)
    standard(root,"soshi","scorpion",1)
    for name,g in (("rice",sack()),("nodachi",nodachi())):
        save(root,"court_jade_"+name,precise(g))

if __name__=="__main__":build(PROJECT/"resource/native_environment")
