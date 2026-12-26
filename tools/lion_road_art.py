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
