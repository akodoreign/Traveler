"""The master’s tide chart follows the actual 120 by 36 tidal causeway."""
from math import pi,cos,sin
from borders.mesh import Mesh
from court_frames import PROJECT,save
from fallen_maps_props import line
from payroll_props import box,plane,precise

PAPER=(244,224,176)
SAFFRON=(223,161,60)
TIDE=(63,121,128)
WHITE=(248,232,184)
MOON=(239,176,73)
LIGHT=(102,164,160)
INK=(53,53,67)
RED=(173,64,36)


def drawing():
    g=Mesh()
    # Seen from the traveler's side. West to east runs along -Z.
    def mark(x,y,h=.0025):
        return (y,h,-x)
    def pen(points,c=INK,w=.00095,h=.0047):
        for a,b in zip(points,points[1:]):
            line(g,mark(*a,h),mark(*b,h),w,c)
    def brush(points,c,h=.003):
        plane(g,[mark(*a,h)for a in points],c)
    def disk(x,y,r,c,h=.00325,zscale=1.):
        brush([(x+r*cos(a*pi/13),y+r*zscale*sin(a*pi/13))for a in range(26)],c,h)
    box(g,0.,0.,0.,.231,.002,.349,PAPER)
    for side in (-1,1):
        for dx,depth,color in ((.109,.0018,RED),(.105,.001,SAFFRON)):
            box(g,side*dx,.00132,0.,depth,.0006,.331,color)
        g.tube('ink',(-.119,0.,side*.17),(.119,0.,side*.17),.006,12,(112,62,39))
        for s in (-1,1):
            g.tube('ink',(s*.11,0.,side*.17),(s*.124,0.,side*.17),.00675,12,SAFFRON)
    # Corresponds to gen_maps.land_bridge() at low water, including the spur
    # at the tide pool. The fine dotted line is the footpath along the sand.
    def grid(i,j):
        return (i-59.5)*.00256,(j-18)*.00256-.023
    def center(i):
        return 16+int(1.8*sin((i-4)*.077)+.5*sin(i*.28))
    brush([grid(0,0),grid(119,0),grid(119,36),grid(0,36)],TIDE,.00173)
    for i in range(3,111,12):
        for j in (2,6,26,31):
            pen([grid(i+k,j+.493*sin(k*1.2))for k in range(6)],LIGHT,.00064,.00223)
    for i in range(119):
        lo=max(0,center(i)-4);hi=center(i)+5
        if i<8 or i>=111:lo,hi=0,36
        if i in range(70,76):hi=26
        brush([grid(i,lo),grid(i+1,lo),grid(i+1,hi),grid(i,hi)],PAPER,.00292)
        if i%4==0:pen([grid(i,center(i)),grid(i+1.7,center(i))],RED,.00109,.00428)
        if i>=8 and i<111:
            for j in (lo,hi):
                pen([grid(i,j),grid(i+1,j)],INK,.00063,.00386)
    disk(*grid(72,22),.0047,TIDE,.0039)
    # The same two hours named on the repeat page.
    for side in (-1,1):
        x=side*.091
        disk(x,.060,.032,MOON if side<0 else RED,.00234)
        pen([(x-.041,.033),(x+.041,.033)],INK)
        for j in range(4):
            k=.014+j*.007
            pen([(x+side*k,.029),(x+side*(k+.009),.029)],LIGHT,.00072)
    # Hare at sunrise.
    disk(-.098,.049,.017,INK,.00315,.74)
    disk(-.084,.061,.010,INK,.00338)
    disk(-.112,.056,.005,WHITE,.00349)
    for a in (.002,.012):
        pen([(-.086,.067),(-.095-a,.080),(-.098-a,.084)],INK,.00276)
    disk(-.079,.064,.0016,WHITE,.00421)
    pen([(-.094,.042),(-.082,.037),(-.074,.037)],INK,.00221)
    # Rooster at sunset.
    disk(.09,.054,.015,INK,.00311,.76)
    disk(.08,.07,.0074,INK,.00381)
    pen([(.083,.072),(.087,.056)],INK,.00613)
    pen([(.077,.074),(.077,.080),(.081,.077),(.085,.08)],WHITE,.00184)
    disk(.078,.070,.0014,WHITE,.00521)
    brush([(.074,.072),(.065,.069),(.074,.067)],INK,.00435)
    for j in range(3):
        pen([(.099,.054),(.109,.072-.004*j),(.118,.074-.004*j),(.122,.064-.003*j)],INK,.00152)
    for x in (.085,.096):
        pen([(x,.047),(x,.037),(x-.004,.035)],INK,.00143)
    for y in (.054,.066,.078):
        pen([(-.035,y),(-.018,y+.002),(-.006,y-.001),(.009,y+.001),(.027,y)],LIGHT,.0011)
    return g


def files():
    return ['harbour_tide.mdl','harbour_tide.pm']


def build(root):
    save(root,'harbour_tide',precise(drawing()))


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
