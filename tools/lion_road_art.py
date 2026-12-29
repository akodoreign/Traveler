"""Field meshes in native world units. Positive Z is north."""
from math import cos,pi,sin
from random import Random
from borders.mesh import Mesh,smdl,pm
from hoshi_roofs import write,TEXTURES
from magonojo_art import wedge

def reeds():
    g,r=Mesh(),Random(413)
    for i in range(91):
        x=r.uniform(-2.9,1.83)
        z=r.uniform(-.89,.05)
        if abs(x)<.34 and z>-.57: continue
        h=r.uniform(.54,1.26)
        u=x+r.uniform(-.23,.09)
        v=z+r.uniform(-.22,.08)
        c=r.choice([(115,127,57),(151,125,42),(185,147,69),(92,122,67)])
        g.tube("paint",(x,-.09,z),(u,h,v),.018,5,col=c)
        if i%4==0:
            g.tube("paint",(u,h-.13,v),(u-.02,h+.103,v),.037,7,col=(134,72,31))
        for j in (-1,1):
            a=(u,h*.42,v)
            b=(u+j*.053,h*.58,v+.017)
            c1=(u+j*r.uniform(.11,.33),h*.78,v-.122)
            for w in ((a,b,c1),(c1,b,a)):
                g.tris("paint",w,[0,1,2],[(0,0),(.5,.5),(1,1)],c)
    for i in range(16):
        wedge(g,r,r.uniform(-2.8,1.96),.05,r.uniform(-.4,.16),.26,r.uniform(.23,.53),.215,(117,115,91))
    return g

def lunch():
    g=Mesh()
    g.box("paint",-.24,.24,-.091,-.054,-.122,.126,col=(169,48,36),faces="nsewtb")
    for x in (-.119,.119):
        for i in range(6):
            u=.096-.011*i
            h=-.057+.024*i
            g.box("paint",x-u,x+u,h,h+.025,-.081,.084,col=(249,242,216))
        g.box("paint",x-.046,x+.046,-.058,.019,-.087,.088,col=(31,47,32))
    for s in (-1,1):
        g.tube("paint",(-.246,-.064,s*.125),(.246,-.064,s*.117),.022,5,col=(203,86,43))
        g.tube("paint",(s*.242,-.064,.12),(s*.242,-.064,-.12),.022,5,col=(223,96,49))
        g.tube("paint",(s*.228,-.061,0),(0,.146,0),.018,5,col=(218,162,90))
        g.tube("paint",(0,.134,0),(s*.057,.171,-.014),.022,5,col=(192,89,48))
    return g

def write_props(project):
    root=project/"resource/native_environment"
    def save(name,g):
        name="lionway_"+name
        materials=list(g.parts)
        mdl,lo,hi=smdl(g,materials)
        mats=[(m,.8,TEXTURES.get(m,"cm_white.png")) for m in materials]
        write(root/(name+".mdl"),mdl)
        write(root/(name+".pm"),pm(name,lo,hi,mats).encode())
    save("reeds",reeds())
    save("rice",lunch())

    save("fork",branch())
    save("sword",sword())
    save("fire",fire())
    save("desk",desk())
    save("page",page())
    save("cloth",cloth())
    save("letter",letter())
    save("bundle",bundle())
    save("brush",brush())
    save("helmet",helmet())
    save("broom",broom())
    save("stone",weight())
    save("bowl",bowl())
    save("stick",stick())
    save("lamp",lamp())


WOOD=(114,67,34)
SOOT=(54,41,38)
PAPER=(245,211,158)
RED=(169,44,29)


def branch():
    g=Mesh()
    for a,b,r in [((0.,.54,0.),(-.18,1.37,-.52),.091),
                  ((-.18,1.37,-.52),(-1.12,1.46,-.76),.062),
                  ((-.42,1.38,-.56),(-.58,1.56,-.89),.032),
                  ((-.81,1.43,-.69),(-1.,1.67,-.53),.038)]:
        g.tube("wood",a,b,r,8,col=(82,55,34))
    return g


def sword():
    # Painted practice sword with a split leather binding at the old mend.
    g=Mesh()
    g.box("wood",-.173,.469,-.043,.043,-.026,.026,faces="nsewtb",col=(227,162,86))
    g.tube("wood",(-.465,0,0),(-.15,0,0),.039,8,col=(131,74,33))
    g.tube("paint",(-.179,0,0),(-.147,0,0),.108,9,col=(165,89,46))
    for i in range(9):
        x=-.435+.027*i
        g.tube("paint",(x,-.003,0.),(x+.012,-.003,0.),.042,8,col=(58,54,58))
    for i in range(3):
        x=.262+.028*i
        g.box("paint",x,x+.018,-.048,.048,-.031,.031,faces="nsewtb",col=RED)
    return g


def page(ink=True):
    g=Mesh()
    g.box("paint",-.215,.215,-.002,.005,-.16,.16,col=PAPER,faces="nsewtb")
    if ink:
        for i in range(6):
            for j in range(6-i%3):
                x=.142-.061*i
                z=.133-.044*j
                g.box("paint",x,x+.012,.005,.007,z-.026,z,faces="nsewtb",col=SOOT)
        g.box("paint",-.185,-.129,.005,.008,-.123,-.064,faces="nsewtb",col=RED)
    return g


def bundle():
    g=Mesh()
    for i in range(7):g.add(page(),at=(0,i*.019,0),yaw=(-1)**i*.16)
    for i in (-1,1):
        g.tube("paint",(.106*i,.154,-.188),(.106*i,.154,.188),.015,6,col=RED)
    return g


def desk():
    g=Mesh()
    for x in (-.38,.38):
        for z in (-.19,.19):
            g.box("wood",x-.039,x+.039,.01,.46,z-.04,z+.04,col=(75,43,23))
    g.box("wood",-.46,.46,.436,.51,-.26,.26,col=WOOD)
    g.add(page(False),at=(.08,.514,0),yaw=.04)
    g.add(bundle(),at=(-.39,.51,0),yaw=-.162)
    g.add(bundle(),at=(-.38,.67,0),yaw=-.074)
    g.tube("paint",(.35,.51,.13),(.35,.575,.13),.065,10,col=SOOT)
    return g


def fire():
    g,r=Mesh(),Random(205)
    for i in range(10):
        h=i*pi/5
        wedge(g,r,.473*cos(h),-.01,.473*sin(h),.168,r.uniform(.145,.228),.14,(104,105,96))
        g.tube("wood",(.41*cos(h),.081,.39*sin(h)),(-.09*cos(h),.28,-.09*sin(h)),.069,6,col=SOOT)
    g.add(page(),at=(.14,.25,.14),yaw=-.73)
    return g


def brush():
    g=Mesh()
    g.tube("paint",(0,0,0),(.021,.304,.01),.014,7,col=WOOD)
    g.tube("paint",(0,.005,0),(-.004,-.068,0),.021,7,col=SOOT)
    return g


def helmet():
    g=Mesh()
    # Folded paper kabuto. Both sides of the flared brim are visible.
    for s in (-1,1):
        for a,b,c in [((-.201,0.,-.153*s),(.201,0.,-.153*s),(0.,.184,0.)),
                      ((s*.201,0.,-.153),(s*.201,.0,.153),(0.,.184,0.)),
                      ((0.,.046,-.174),(s*.258,.18,-.144),(s*.157,.012,-.152))]:
            g.tris("paint",[a,b,c],[0,1,2],[(0,0),(.5,.5),(1,1)],PAPER)
            g.tris("paint",[c,b,a],[0,1,2],[(0,0),(.5,.5),(1,1)],(238,174,70))
    g.box("paint",-.18,.18,.009,.048,-.168,-.147,col=(197,136,51))
    return g


def letter():
    g=Mesh()
    for i in range(3):
        g.box("paint",-.192+.01*i,.184,i*.009,i*.009+.009,-.098,.096-.007*i,col=PAPER)
    for x,z,s in ((-.047,.016,-1),(.025,.003,1)):
        g.tube("paint",(x,.027,z),(x,.041,z),.032,6,col=RED)
        g.tube("paint",(x,.033,z),(s*.185,.035,z+.014),.008,5,col=RED)
    return g


def cloth():
    g=Mesh()
    blue=(55,90,143)
    for i in range(6):
        r=.166+.034*sin(i*pi/5)
        g.tube("paint",(0,.039*i,0),(0,.039*(i+1),0),r,9,col=blue if i!=2 else PAPER)
    for s in (-1,1):
        g.tube("paint",(s*.103,.203,0),(0,.275,0),.060,6,col=blue)
        g.tube("paint",(0,.28,0),(s*.129,.312,0),.035,6,col=blue)
    return g


def broom():
    g=Mesh()
    g.tube("wood",(0,.184,0),(.29,1.25,0),.024,7,col=WOOD)
    for i in range(-7,8):
        g.tube("paint",(i*.02,.007,0),(.013+i*.005,.275,0),.021,6,col=(195,140,54))
    g.box("paint",-.068,.082,.19,.223,-.03,.03,col=RED)
    return g


def weight():
    g=Mesh()
    g.tube("stone",(0,-.041,0),(.012,.042,.02),.103,10,col=(85,73,64))
    return g


def bowl():
    g=Mesh()
    g.box("wood",-.212,.212,0.,.38,-.205,.205,col=WOOD)
    g.tube("paint",(0,.381,0),(0,.519,0),.178,14,col=RED)
    g.tube("paint",(0,.515,0),(0,.549,0),.19,14,col=(222,163,68))
    g.tube("paint",(0,.543,0),(0,.553,0),.152,14,col=(171,161,157))
    return g


def stick():
    g=Mesh()
    g.tube("paint",(0,0,0),(.027,.39,0),.012,7,col=(103,56,36))
    g.tube("paint",(.027,.389,0),(.03,.432,0),.018,7,col=(255,112,36))
    return g


def lamp():
    g=Mesh()
    for x,z in ((-.06,-.026),(.066,.022)):
        g.tube("stone",(x,.01,z),(x,.56,z),.075,6,col=(137,136,124))
    g.box("paint",-.145,.145,.27,.35,-.09,.069,col=(152,40,28))
    g.box("stone",-.19,.19,.55,.63,-.132,.131,col=(126,122,118))
    return g
