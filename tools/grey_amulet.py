"""White hair dye, a lacquered half-mask, and the scratched reverse of a river pebble."""
from math import sin,cos,pi
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import box,precise,plane
from sleet_tube import BLACK,LAC,GOLD,WOOD,PAPER,cyl

CRANE=(32,127,157)
SNOW=(249,248,234)
DARK=(66,73,91)
GREY=(127,139,151)
CUT=(44,45,57)


def mask():
    g=Mesh()
    def p(i,j):
        x=(i-10.)*.00674
        y=.007+.027*cos((i-10.)*.148)
        z=(j-4.)*.0119+.007*abs(i-10.)/10.
        if 7<=i<=13:
            z-=.014*cos((i-10.)*.52)*(1.-j/10.)
            y+=.017*cos((i-10.)*.52)*(1.-j/10.)
        return x,y,z
    for i in range(20):
        for j in range(8):
            eye=2<=i<=7 or 12<=i<=17
            if eye and j in (3,4) and (j==4 or i not in (2,7,12,17)):continue
            a,b,c,d=p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1)
            color=CRANE if j==7 or (eye and j==5) else GOLD if j==6 else SNOW
            plane(g,[a,b,c,d],color)
            if i in (0,19):
                u,v=(a,d)if i==0 else(b,c)
                plane(g,[u,v,(v[0],0.,v[2]),(u[0],0.,u[2])],CRANE)
    for s in (-1,1):
        g.tube("ink",(.061*s,.013,.031),(.079*s,.002,.071),.0018,6,CRANE)
        g.tube("ink",(.079*s,.002,.071),(.093*s,.002,.052),.0018,6,CRANE)
    return g


def dye():
    g=Mesh()
    for r,y,h,t in ((.033,0.,.008,BLACK),(.038,.008,.058,CRANE),(.039,.056,.009,GOLD),
                    (.037,.065,.002,LAC),(.031,.067,.002,SNOW)):
        cyl(g,0.,y,0.,r,h,t,23)
    for i in range(3):
        g.tube("ink",(-.021+.007*i,.068,.003),(.003+.008*i,.068,.014),.002,6,SNOW)
    cyl(g,-.069,0.,.012,.032,.009,CRANE)
    cyl(g,-.069,.009,.012,.017,.004,GOLD)
    return g


def reverse():
    g=Mesh()
    for y,r,h,t in ((0.,.041,.005,DARK),(.005,.045,.011,GREY),(.016,.042,.003,GREY)):
        cyl(g,0.,y,0.,r,h,t,28)
    cyl(g,0.,.019,.033,.0036,.001,CUT)
    for i in range(2):
        s=1 if i%2 else -1
        g.tube("ink",(.001*s,.0197,.033),(.013*s,.003,.071),.0012,5,GOLD)
    for s in (1,-1):g.tube("ink",(.013*s,.003,.071),(.036*s,.0013,.078),.0011,6,GOLD)
    def etch(a,b,c,d):
        g.tube("ink",(a,.0192,b),(c,.0192,d),.00073,5,CUT)
    # Three trees form the traditional forest character 森.
    def tree(x,z,d):
        etch(x-d,z,x+d,z);etch(x,z+d*.58,x,z-1.27*d)
        etch(x,z-.047*d,x-1.02*d,z-1.03*d)
        etch(x,z-.047*d,x+.93*d,z-1.04*d)
    tree(-.009,.011,.011)
    tree(-.018,-.01,.009)
    tree(.001,-.01,.009)
    etch(.012,-.019,.027,.018);etch(.016,.011,.027,.018);etch(.027,.018,.029,.004)
    return g


def files():return ["tent_"+k+"."+s for k in ("mask","dye","stone") for s in ("mdl","pm")]


def build(root):
    for k,f in (("mask",mask),("dye",dye),("stone",reverse)):
        save(root,"tent_"+k,precise(f()))


if __name__=="__main__":build(PROJECT/"resource/native_environment")
