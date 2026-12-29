"""Props and an isolated wake-up animation for Kamatori's three requests."""
from math import sin,cos,pi
from random import Random

from borders.mesh import Mesh,smdl,pm
from hoshi_roofs import write,TEXTURES
from magonojo_art import wedge

GOLD=(244,180,69)
CEDAR=(153,95,47)
RED=(162,36,22)
BLUE=(32,89,106)
SILK=(253,236,185)

def disk(g,x,y,z,r,h,col):
    g.tube("paint",(x,y,z),(x,y+h,z),r,14,col=col)

def stand():
    g=Mesh()
    for x in (-.612,.612):
        for z in (-.2,.2):
            g.box("wood",x-.047,x+.047,0.,.522,z-.042,z+.042,col=CEDAR)
    g.box("wood",-.716,.716,.447,.52,-.275,.275,col=CEDAR)
    for x in (-.55,-.26,.02,.31,.58):
        g.box("paint",x-.106,x+.106,.241,.489,-.288,-.276,col=BLUE)
        g.box("paint",x-.083,x+.083,.269,.298,-.29,-.288,col=SILK)
    return g

def bowl(food=False):
    g=Mesh()
    for i in range(5): disk(g,0,.038*i,0,.088+i*.028,.039,BLUE if i!=3 else GOLD)
    disk(g,0,.19,0,.17,.013,(218,150,52) if food else (109,138,61))
    if food:
        for x,z in ((.088,.06),(-.076,-.01),(.04,-.065)):
            disk(g,x,.202,z,.042,.012,SILK)
    return g

def mound():
    g=Mesh()
    disk(g,0,0,0,.068,.008,SILK)
    for i in range(3): disk(g,0,.008+.012*i,0,.049-.011*i,.013,(184,103,30))
    return g

def leaf(dry=False):
    g=Mesh()
    g.tube("paint",(-.21,0.,0.),(.179,.036,0.),.009,6,col=(173,196,72))
    for j in (-1,1):
        p=[(-.14,.006,0.),(-.041,.017,.074*j),(.179,.036,0.),(.016,.021,.0)]
        for face in (p,p[::-1]):
            g.quad("paint",face,col=((187,61,26) if j==1 else (251,177,60)) if dry else ((46,152,53) if j==1 else (120,183,65)))
    return g

def fallen():
    return leaf(True)

def tea():
    g,r=Mesh(),Random(122)
    for i in range(11):
        x=r.uniform(-.489,.489)
        z=r.uniform(-.251,.251)
        y=r.uniform(.451,.68)
        g.tube("wood",(x*.73,0.,z),(x,y,z),.024,6,col=(96,63,25))
        for j in range(6):
            a=j*1.85+i
            g.add(leaf(),at=(x+.121*cos(a),y-.16+.038*j,z+.121*sin(a)),yaw=-a)
    return g

def rock():
    g,r=Mesh(),Random(931)
    for x,h,w,z in ((-.53,.39,.31,.15),(-.14,.75,.57,.04),(.24,.54,.49,-.07),(.56,.24,.32,.06)):
        wedge(g,r,x,-.062,z,w,h,w*.78,(134,133,120))
    return g

def medicine():
    g=Mesh()
    for i,r in enumerate((.165,.21,.217,.198,.143,.116,.133)):
        disk(g,0,.066*i,0,r,.068,BLUE if i!=2 else SILK)
    disk(g,0,.463,0,.111,.061,CEDAR)
    for j in (-1,1):
        g.box("paint",-.058,.058,.156,.191,.217*j-.006,.217*j+.006,col=RED)
    return g

def flowers():
    g=Mesh()
    disk(g,0,0,0,.116,.224,BLUE)
    disk(g,0,.22,0,.114,.021,GOLD)
    for j in range(5):
        a=j*2.318
        x=.183*cos(a)
        z=.121*sin(a)
        y=.442+.092*cos(j*4.51)
        g.tube("paint",(0,.107,0),(x,y,z),.012,6,col=(53,117,56))
        for i in range(5): disk(g,x+.054*cos(1.257*i),y,z+.054*sin(1.257*i),.047,.034,SILK if j%2 else (239,89,71))
        disk(g,x,y+.014,z,.042,.04,GOLD)
    return g

def lamps():
    g=stand()
    for i in range(5):
        x=(i-2)*.304
        y=.62+abs(i-2)*.133
        disk(g,x,.52,0,.117,.051,RED)
        disk(g,x,.568,0,.041,y-.568,GOLD)
        disk(g,x,y,0,.124,.052,BLUE)
        disk(g,x,y+.051,0,.134,.021,GOLD)
    return g

def spoon():
    g=Mesh()
    disk(g,-.116,0,0,.072,.03,GOLD)
    g.tube("wood",(-.074,.013,.0),(.24,.053,.0),.023,7,col=CEDAR)
    return g

def wake():
    # EP440 is a flat nine-bone quadruped, in centimetres. Fold the paws
    # forward and curve the tail around the flank before raising the head.
    from human_fit import motion
    from foe_fidgets import motion_bytes,product,rotation
    parts=motion("native_foe/EP440")
    tracks=[]
    for p in parts:
        name=p["name"]
        base=p["keys"][0]
        x,y,z=base["p"]
        px,py,pz,angle,turn={
            "root":(-10,16,0,0,0),
            "head":(29,17,1,-15,38),
            "tail0":(-17,18,0,-8,-44),
            "tail1":(-27,9,-10,-32,-99),
            "tail2":(-20,6,-21,-33,-141)
        }.get(name,(x,16,z,70 if name.startswith("front") else 65,0))
        track=[]
        for i in range(31):
            t=min(1.,max(0.,(i-(0 if name=="head" else 5))/23.))
            f=.5+.5*cos(pi*t)
            track.append(dict(p=(x+(px-x)*f,y+(py-y)*f,z+(pz-z)*f),
                              q=product(rotation(angle*f,turn*f,0),base["q"]),s=base["s"]))
        tracks.append(track)
    return motion_bytes(parts,tracks)

def write_props(project):
    root=project/"resource/native_environment"
    for model in (stand,mound,leaf,fallen,tea,rock,medicine,flowers,lamps,spoon,"soup"):
        g=bowl(True) if model=="soup" else model()
        name="kamatori_"+("soup" if model=="soup" else model.__name__)
        mats=list(g.parts)
        mesh,lo,hi=smdl(g,mats)
        write(root/(name+".mdl"),mesh)
        rows=[(m,.8,TEXTURES.get(m,"cm_white.png")) for m in mats]
        write(root/(name+".pm"),pm(name,lo,hi,rows).encode())
    write(root/"kamatori_wake.mot",wake())
