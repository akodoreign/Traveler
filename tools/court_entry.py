"""The west approach of Kyuden Isawa. Open court gate, posted docket, tile ends."""
from math import sin,cos,pi
from borders.mesh import Mesh
from court_frames import PROJECT, save

UMBER=(72,41,31)
BLACK=(41,31,35)
SLATE=(54,61,71)
TILE=(92,99,114)
CEDAR=(148,75,38)
WOOD=(192,104,53)
OCHRE=(221,151,61)
BRASS=(238,183,94)
ORANGE=(187,55,22)
WHITE=(246,229,194)


def court():
    g=Mesh()
    def box(x,y,z,w,h,d,c,mat="ink"):
        g.box(mat,x-w*.5,x+w*.5,y-h*.5,y+h*.5,z-d*.5,z+d*.5,col=c)
    def rod(a,b,r,c,n=8):
        g.tube("ink",a,b,r,n,col=c)
    def medallion(x,y,z,r):
        rod((x,y,z+.018),(x,y,z),r,BRASS,24)
        rod((x,y,z),(x,y,z-.008),.84*r,ORANGE,24)
        # Five hammered drops inside the brass rim.
        for i in range(5):
            a=2*pi*i/5
            X=x+.49*r*sin(a)
            Y=y+.49*r*cos(a)
            rod((X,Y,z-.006),(X,Y,z-.017),r*.19,BRASS)
    for s in (-1,1):
        x=1.64*s
        box(x,.105,0,.67,.26,.67,(183,173,161),"stone")
        box(x,.26,0,.57,.09,.57,(209,203,183),"stone")
        box(x,.395,0,.429,.19,.429,BLACK)
        box(x,1.81,0,.38,2.68,.38,(229,181,144),"wood")
        for y in (.5,2.41,2.91):
            box(x,y,0,.416,.091,.416,UMBER)
            box(x,y+.027,0,.423,.018,.423,OCHRE)
        for side in (-1,1):
            for t in (-1,1):
                box(x+.163*t,1.47,.194*side,.017,1.82,.011,CEDAR)
            for y in (.49,2.4):
                rod((x,y,.196*side),(x,y,.222*side),.032,BRASS)
        for i in range(3):
            box(x,2.99+.117*i,0,.565+.189*i,.103,.51+.225*i,
                (CEDAR,UMBER,WOOD)[i])
        # Bronze pins over the joint plates. A timber lintel keeps the passage open.
        for d in (-1,1):
            rod((x-.1*s,2.49,.076*d),(x-.634*s,2.98,.076*d),.081,CEDAR)
            box(x,3.11,.466*d,.225,.161,.07,UMBER)
            rod((x,3.11,.497*d),(x,3.11,.518*d),.042,OCHRE)
        # Ribbed lanterns on the court side of the brackets.
        lx=.989*s
        rod((lx,2.94,-.181),(lx,2.94,-.331),.021,UMBER)
        rod((lx,2.69,-.31),(lx,2.98,-.31),.017,BLACK)
        rod((lx,2.33,-.31),(lx,2.755,-.31),.099,UMBER,12)
        for n in range(8):
            y=2.36+n*.045
            radius=.147+.046*sin(pi*(n+.5)/8)
            rod((lx,y,-.31),(lx,y+.042,-.31),radius,WHITE if 1<n<6 else OCHRE,16)
    for y,w,h,c in ((2.85,4.21,.19,UMBER),(2.966,4.32,.053,CEDAR),
                     (3.096,3.98,.184,WOOD),(3.295,4.71,.147,UMBER)):
        box(0,y,0,w,h,.442,c)
    box(0,2.942,-.251,.657,.372,.058,OCHRE)
    box(0,2.942,-.284,.608,.321,.028,BLACK)
    medallion(0,2.942,-.325,.144)
    # Grey fired tiles. Slightly rising eaves, a deep lower fascia, rounded tile tips.
    def roof(x,z):
        return (x,3.84-.59*abs(z)+.147*z*z+.161*(x/2.59)**4,z)
    for side in (-1,1):
        for i in range(-17,18):
            x=.15*i
            for j in range(3):
                z=side*j*.371
                z1=side*(j+1)*.371
                a,b=roof(x,z),roof(x,z1)
                rod(a,b,.048,TILE if i%3 else (113,119,129))
                if i==17:continue
                quad=[a,b,roof(x+.15,z1),roof(x+.15,z)]
                if side<0:quad.reverse()
                g.quad("ink",quad,col=SLATE)
                g.quad("ink",quad[::-1],col=BLACK)
            a=roof(x,side*1.113)
            b=x,a[1],a[2]+side*.054
            rod(a,b,.062,TILE,10)
            if i<17:
                c=roof(x+.15,side*1.113)
                g.quad("ink",[a,c,(c[0],c[1]-.113,c[2]),(x,a[1]-.113,a[2])][::-side],col=UMBER)
            if i%2==0:
                rod((x,3.216,0),(x,a[1]-.061,a[2]),.039,UMBER)
        for i in range(8):
            rod(roof(i*side*2.55/8,0),roof((i+1)*side*2.55/8,0),.106,SLATE,12)
        rod(roof(side*2.55,0),(side*2.635,4.1,0),.114,TILE)
    # Docket attached to the south post on the side facing arriving petitioners.
    # The player's approach and the return from the failed trial are east of it.
    x,y,z=-1.465,1.24,-.642
    for h in (.945,1.576):
        rod((-1.64,h,-.105),(-1.503,h,z+.035),.061,UMBER)
    box(x,y,z,.924,1.11,.105,UMBER)
    box(x,y,z-.061,.857,1.045,.027,OCHRE)
    box(x,y,z-.083,.812,1.,.035,BLACK)
    box(x,y,z-.106,.71,.897,.022,WHITE,"silk")
    box(x,y+.61,z,1.093,.116,.29,CEDAR)
    box(x,y+.697,z,1.169,.076,.344,SLATE)
    for i,n in enumerate((5,6,4,6,5)):
        for j in range(n):
            box(x+.25-i*.124,y+.353-j*.093,z-.121,.029,.056-.008*((i+j)%3),.012,UMBER)
    medallion(x+.162,y-.288,z-.149,.109)
    return g


if __name__=="__main__":
    save(PROJECT/"resource/native_environment","isawa_court_entry",court())
