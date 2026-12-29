"""The guest-house veranda where Haruki first sees Mieko in the snow."""
from math import sin,cos,pi
from random import Random
from borders.mesh import Mesh
from court_frames import PROJECT,save,GOLD,BRONZE,CREAM
from stacks_props import line,box,BLACK,CEDAR,WALNUT,INDIGO

WOOD=(124,61,40)
CYAN=(145,168,180)
TIMBER=(63,42,39)
ICE=(223,231,237)
SUN=(249,201,116)
ASH=(89,68,59)


def room():
    m=Mesh()
    # The narrow north wing has an open threshold on the left and a
    # shuttered lantern room to the right. A view in over the snowy sill.
    for i in range(15):
        x=-2.7+i*.36
        col=(138+4*(i%5),83+4*(i%4),53+3*(i%3))
        box(m,x,x+.354,-.05,.015,-1.03,2.33,col)
    box(m,-2.7,2.7,.01,.09,-1.055,-.982,WALNUT)
    box(m,-2.7,2.7,0.,2.04,2.25,2.38,TIMBER)
    for x in (-2.65,2.65):
        box(m,x-.06,x+.06,.01,2.388,0.,2.28,WOOD)
    for x in (-2.64,-2.,-.83,.83,2.64):
        box(m,x-.062,x+.062,.00,2.388,-.072,.072,WALNUT)
        box(m,x-.078,x+.078,.01,.15,-.077,.077,TIMBER)
        box(m,x-.08,x+.08,1.723,1.97,-.09,.09,BRONZE)
    box(m,-2.7,2.7,1.97,2.41,-.10,.102,WOOD)
    for x,X,n in ((-2.59,-2.042,3),(.88,2.59,10)):
        box(m,x,X,.04,1.99,-.015,.016,(240,197,150))
        for i in range(n):
            y=x+i*(X-x)/n
            box(m,y,y+.029,.04,1.97,-.041,.04,WOOD)
        for h in range(8):
            y=.035+h*.274
            box(m,x,X,y,y+.03,-.055,.04,WALNUT)
    box(m,-.80,.80,.015,.735,-.024,.035,WOOD)
    for i in range(8):
        box(m,-.795+.2*i,-.759+.2*i,.03,.70,-.062,-.018,WALNUT)
    for h in (.66,1.898):
        box(m,-.90,.90,h,h+.085,-.14,.09,TIMBER)
    for s in (-1,1):
        box(m,s*.74-.025,s*.74+.025,.67,1.927,-.022,.025,BRONZE)
    # Flanking panels are recessed and the opening reveals a room behind.
    box(m,-1.6,1.6,.1,1.84,2.16,2.17,(129,81,49))
    for i in range(12):
        x=-1.5+.25*i
        box(m,x,x+.03,.14,1.84,2.124,2.19,WALNUT)
    for x in (-1.32,1.32):
        box(m,x-.16,x+.16,.23,1.46,1.768,2.09,SUN)
        for z in (1.76,2.06):
            for side in (-.16,.16):
                box(m,x+side-.022,x+side+.022,.22,1.48,z-.02,z+.02,TIMBER)
        for y in (.02,.22,.69,1.41):
            box(m,x-.20,x+.20,y,y+.056,1.724,2.17,WALNUT)
    # Deep snowy overhang and clay roof caps.
    box(m,-2.92,2.92,2.16,2.33,-.33,2.43,TIMBER)
    for x in range(-13,14):
        a=x*.219
        line(m,(a,2.35,-.38),(a,2.49,2.5),.112,(68,72,82))
        line(m,(a,2.35,-.413),(a,2.35,-.39),.07,(147,147,151))
        box(m,a-.101,a+.101,2.115,2.161,-.32,.09,WOOD)
    box(m,-3.01,3.01,2.46,2.61,-.406,2.56,ICE)
    r=Random(361)
    for n in range(73):
        x=r.uniform(-2.902,2.903)
        line(m,(x,2.477,-.39),(x+.12,2.478,-.4),r.uniform(.032,.111),ICE)
    for x in (-2.46,2.42):
        line(m,(x,2.15,-.30),(x,1.537,-.30),.018,BLACK)
        for y,w,c in [(1.736,.098,BLACK),(1.475,.184,SUN),(1.435,.105,WOOD)]:
            a=1.736 if c==SUN else y+.061
            line(m,(x,y,-.30),(x,a,-.30),w,c)
        for y in (1.475,1.542,1.655,1.71):
            line(m,(x,y,-.30),(x,y+.024,-.30),.193,WOOD)
        line(m,(x,1.302,-.30),(x,1.447,-.30),.022,BRONZE)
    return m


def shutter():
    m=Mesh()
    box(m,-.40,.40,.048,1.96,-.05,-.01,(224,192,148))
    for i in range(6):
        a=-.4+.154*i
        box(m,a,a+.035,.04,1.979,-.067,.01,WALNUT)
    for i in range(8):
        y=.04+.238*i
        box(m,-.39,.39,y,y+.028,-.08,.0,WOOD)
    return m


def print_pair():
    m=Mesh()
    # Each stride appears after a foot lands and is confined to this night.
    for s in (-1.,1.):
        x=s*.103
        z=s*.158
        for r,t in ((.036,-.067),(.045,-.002),(.052,.048)):
            line(m,(x,.0,z+t),(x,.008,z+t),r,(115,142,170))
    return m


def eyes():
    # Local head coordinates of side_mieko's two almond-shaped eyes in the
    # upright first pose. The tiny reflections vanish with the blink.
    g=Mesh()
    for side in (-1.,1.):
        def at(u,v,w=0.):
            z=2.812+1.675*u
            x=7.677-.535*u-.283*u*u+.18*v+w
            y=10.072+.543*v+.202*u
            return (side*z,.09346*x+.99562*y,.99562*x-.09346*y)
        for j in range(14):
            u=2*j/14-1.
            U=2*(j+1)/14-1.
            a=sin(pi*(u+1.)*.5)**.71
            b=sin(pi*(U+1.)*.5)**.71
            f=[at(u,-a),at(U,-b),at(U,b),at(u,a)]
            g.quad("ink",f,col=(8,15,24))
            g.quad("ink",f[::-1],col=(8,15,24))
        line(g,at(.02,.31,.13),at(.21,.455,.13),.064,(170,220,236))
        line(g,at(-.27,-.635,.125),at(.4,-.568,.125),.05,(58,116,151))
    return g


def shiver():
    import numpy as np
    from motfile import load
    from drop_soup_motion import local_matrix,matrix,quaternion,smooth
    from quarry_motion import blend
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    keys=[[] for _ in parts]
    # The stare breaks, shoulders close in, then each hand finds the opposite sleeve.
    for t in range(81):
        h=smooth(t,0,17)
        shrug=smooth(t,7,37)
        glance=smooth(t,8,31)-.83*smooth(t,44,73)
        world,aims={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2186],0.)
            tilt={"head":.092-.12*h-.344*glance,"spine":-.095*shrug-.16*glance}.get(n)
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                side=np.sign(shoulder[2])
                start=np.array((9.,62.,side*16.))
                folded=np.array((14.+glance*8.,76.+(4. if side<0 else -2.)-glance*3.,-side*10.2))
                hands(b,named,shoulder,start+(folded-start)*shrug,aims)
            if n in aims:
                local=aims[n]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if keys[i] and keys[i][-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            keys[i].append(key)
    return motion_bytes(parts,keys)


if __name__=="__main__":
    root=PROJECT/"resource/native_environment"
    (root/"snow_window_shiver.mot").write_bytes(shiver())
    for k,m in (("wing",room()),("screen",shutter()),("steps",print_pair()),("eyes",eyes())):
        save(root,"snow_window_"+k,m)