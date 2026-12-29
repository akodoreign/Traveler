"""Magonojo riverbank and shrine. Original field props and a seated/standing bank."""
from math import cos,pi,sin
from random import Random

from borders.mesh import Mesh,smdl,pm
from hoshi_roofs import write,TEXTURES

BLACK=(48,43,44)
BURNT=(80,63,53)
PINE=(169,113,78)
STONE=(157,163,171)


def stamp(g,y):
    # Crane wings over the army's rice-and-arrow packing mark.
    g.tube("paint",(0,y,0),(0,y+.009,0),.225,40,col=(32,79,111))
    g.tube("paint",(0,y+.009,0),(0,y+.02,0),.202,40,col=(244,226,178))
    for sign in (-1,1):
        for i in range(4):
            g.tube("paint",(.051*sign,y+.024,-.02-i*.024),
                   ((.152-.014*i)*sign,y+.024,.111-i*.057),.014,6,col=(29,74,103))
    g.tube("paint",(0,y+.024,-.15),(0,y+.024,.114),.017,6,col=(39,83,113))
    g.tube("paint",(0,y+.027,.104),(0,y+.039,.104),.036,10,col=(169,45,32))
    for s in (-1,1):
        x=.288*s
        for i in range(5):
            g.box("paint",x-.025,x+.025,y+.001,y+.005,.094-i*.058,.126-i*.058,col=(53,41,39))
    g.box("paint",.259,.332,y+.001,y+.007,-.200,-.136,col=(167,38,28))


def crate(lid=False):
    g=Mesh()
    if not lid:
        for i in range(4):
            g.box("wood",-.42,.42,-.33+i*.164,-.17+i*.164,-.32,.32,faces="nsewtb",col=[BURNT,(126,86,52),(106,68,43),BLACK][i])
        for x in (-.358,.358):
            g.box("wood",x-.032,x+.032,-.34,.34,-.332,.332,faces="nsewtb",col=BLACK)
        for s in (-1,1):
            g.tube("wood",(-.31,-.272,s*.325),(.31,.28,s*.325),.041,4,col=BURNT)
    y=0. if lid else .337
    for i in range(5):
        z=-.325+i*.13
        g.box("wood",-.424,.424,y-.025,y+.024,z,z+.126,faces="nsewtb",col=(174-i*14,118-i*9,80-i*7))
    for x in (-.379,.379):
        g.box("wood",x-.036,x+.036,y+.022,y+.055,-.331,.331,faces="nsewtb",col=BLACK)
        for z in (-.288,.288):
            g.tube("paint",(x,y+.052,z),(x,y+.061,z),.014,7,col=(189,142,75))
    stamp(g,y+.025)
    return g


def splinters():
    # The guards dispose of their boxes. One shattered packing case remains
    # in the ashes with a handful of rice and the broken shafts inside.
    g=Mesh()
    for i in range(4):
        x=-.4+.203*i
        h=(.18,.24,.12,.33)[i]
        g.box("wood",x,x+.194,-.33,h,.271,.316,col=(97,67,49))
        g.box("wood",x,x+.194,-.33,h-.19,-.292,-.257,col=BURNT)
    for x in (-.385,.374):
        g.box("wood",x-.024,x+.024,-.34,.22,-.29,.31,col=BLACK)
    g.box("paint",-.32,.32,-.309,-.168,-.22,.19,col=(208,182,128))
    for i in range(4):
        g.tube("wood",(.21-.025*i,-.16,-.09),(.13-.073*i,.29,.04+.04*i),.014,6,col=BLACK)
        g.tube("paint",(.13-.073*i,.29,.04+.04*i),(.12-.074*i,.37,.062+.04*i),
               .021,5,col=(212,201,167))
    g.add(crate(True),at=(.248,.09,-.166),yaw=-.21)
    return g


def wedge(g,r,x,y,z,w,h,d,color):
    angles=[i*pi/3+r.uniform(0,.32) for i in range(6)]
    low=[(x+w*cos(a),y,z+d*sin(a)) for a in angles]
    high=[(x+w*.75*cos(a)-w*.09,y+h*r.uniform(.62,1.),z+d*.8*sin(a)) for a in angles]
    for i in range(6):
        g.quad("stone",[low[i-1],high[i-1],high[i],low[i]],col=color)
        g.tris("stone",[high[i-1],(x,y+h,z),high[i]],[0,1,2],[(0,0),(.4,.2),(1,1)],color)


def warehouses():
    g,r=Mesh(),Random(870)
    for i in range(35):
        x=-8+i*.47
        wedge(g,r,x,-.14,.1,.82,r.uniform(.27,.38),r.uniform(.68,1.18),(98,97,89))
    for x,wide in ((-4.65,2.7),(.43,2.32),(5.0,1.68)):
        g.box("stone",x-wide,x+wide,.04,.31,-1.2,.52,col=(129,125,113))
        g.box("wood",x-wide,x+wide,.31,.42,-1.21,.48,col=BURNT)
        a=x-wide
        span=wide*.8
        eave=r.uniform(1.83,2.3)
        peak=eave+.56
        # Surviving gable on two full-height bays. The joists, ridge and
        # remains of the roof carry right through to the standing posts.
        for i in range(6):
            u=a+2*wide*i/5
            h=eave if i<3 else r.uniform(.53,1.71)
            for z in (-1.16,.4):
                g.box("wood",u-.074,u+.074,.34,h,z-.074,z+.074,col=BLACK)
            if i<3:
                g.tube("wood",(u,eave-.04,.78),(u,peak,-.38),.067,6,col=BURNT)
                g.tube("wood",(u,peak,-.38),(u,eave-.04,-1.53),.067,6,col=BLACK)
                g.box("wood",u-.046,u+.046,eave-.067,eave+.022,-1.23,.45,col=BLACK)
        for z,h in ((-.38,peak),(.4,eave),(-1.16,eave)):
            g.box("wood",a-.11,a+span+.13,h-.079,h+.056,z-.065,z+.065,col=BLACK)
        # Rough burnt plaster in the rear; blackened, missing boards on
        # the water side exposing the debris in each storehouse.
        for i in range(20):
            u=a+i*wide/10
            h=eave-.03 if i<8 else r.uniform(.6,1.27)
            g.box("wall",u,u+.099*wide,.36,h,-1.16,-1.04,col=(87,73,65))
            if i<4 or r.random()<.61:
                h=eave-.07 if i<4 else r.uniform(.53,1.16)
                c=r.choice((BURNT,(72,51,36),(105,79,63),BLACK))
                g.box("wood",u,u+.093*wide,.36,h,.33,.417,col=c)
                g.box("wood",u,u+.093*wide,h-.15,h,.418,.429,col=BLACK)
        for i in range(12):
            g.tube("wood",(x+r.uniform(-wide,wide),.46,-.9),
                   (x+r.uniform(-wide,wide),r.uniform(.45,.83),.39),.068,5,col=BLACK)
        g.tube("wood",(a+span,eave-.21,.4),(x+wide*.66,.48,.4),.067,5,col=BURNT)
        g.tube("wood",(x+.14,.5,.43),(x+wide,1.37,.43),.069,5,col=BLACK)
        for i in range(int(span/.159)+1):
            if i>5 and r.random()<.31: continue
            u=a+.159*i
            for d in (-1,1):
                end=1.15*r.uniform(.76,1.) if i>3 else 1.15
                g.tube("tiles",(u,peak+.057,-.38),(u,peak+.057-end*.5,-.38+d*end),
                       .079,6,col=(54,47,48))
        for i in range(10):
            u=x+r.uniform(-wide,wide)
            wedge(g,r,u,.37,r.uniform(-.5,.48),.17,.18,.15,(91,76,67))
    return g


def ruins():
    # Inside face of the smashed entrance, splintered panels in the grass
    # and the offering bowls scattered below the steps.
    g,r=Mesh(),Random(78)
    entry=Mesh()
    entry.box("wood",-.61,.61,.03,2.23,-.19,.15,col=(16,14,12))
    for x in (-.61,.61):
        entry.box("wood",x-.049,x+.049,.03,2.32,-.223,.17,col=BLACK)
        for j in range(3):
            entry.box("paint",x-.076,x+.076,.4+j*.59,.52+j*.59,-.236,-.211,col=(147,86,40))
    entry.box("wood",-.8,.8,2.23,2.32,-.214,.07,col=BURNT)
    for i in range(5):
        entry.tube("wood",(-.5+.25*i,2.23,-.15),(-.525+.24*i,r.uniform(1.47,1.86),-.206),.06,5,col=BURNT)
    entry.tube("wood",(-.618,.44,-.23),(.14,1.70,-.224),.063,5,col=BURNT)
    g.add(entry,at=(-.14,0,.51))
    for side in (-1,1):
        panel=Mesh()
        for i in range(5):
            panel.box("wood",-.376+i*.15,-.233+i*.15,.02,.084,-.7,.671-r.uniform(0,.32),col=PINE)
        for z in (-.54,.12):
            panel.box("wood",-.4,.4,.083,.145,z,z+.1,col=BURNT)
        g.add(panel,at=(side*1.45,.04,-.61),yaw=side*.54)
    for i in range(35):
        x=r.uniform(-2.47,2.7)
        if abs(x)<.59:continue
        wedge(g,r,x,-.035,r.uniform(-1.68,.08),r.uniform(.082,.23),r.uniform(.09,.27),.124,STONE)
    for x,z in ((2.1,-1.77),(-1.16,-1.96),(1.74,-1.89)):
        g.tube("paint",(x,.021,z),(x+.026,.09,z),.132,14,col=(114,42,26))
        g.tube("paint",(x+.026,.091,z),(x+.026,.102,z),.121,14,col=(215,158,75))
        g.tube("paint",(x+.026,.102,z),(x+.026,.106,z),.107,14,col=(44,25,20))
    return g


def write_props(project):
    root=project/"resource/native_environment"
    def save(name,g):
        name="magonojo_"+name
        materials=list(g.parts)
        mdl,lo,hi=smdl(g,materials)
        mats=[(m,.8,TEXTURES.get(m,"cm_white.png")) for m in materials]
        write(root/(name+".mdl"),mdl)
        write(root/(name+".pm"),pm(name,lo,hi,mats).encode())
    save("crate",crate())
    save("splinters",splinters())
    save("lid",crate(True))
    save("shore",warehouses())
    save("shrine",ruins())
    r=Random(18)
    g=Mesh()
    for i in range(40):
        x,z=r.uniform(-.98,.98),r.uniform(-.5,.5)
        wedge(g,r,x,.005,z,r.uniform(.10,.32),r.uniform(.055,.13),.122,BLACK if i%3 else BURNT)
    for i in range(10):
        x,z=r.uniform(-.92,.55),r.uniform(-.45,.45)
        g.tube("wood",(x,.12,z),(x+.39,.135,z+.17),.027,5,col=BLACK)
    save("ash",g)
    g=Mesh()
    wedge(g,r,0,.0,0,.145,.51,.126,STONE)
    g.tube("paint",(0,.12,0),(0,.17,0),.15,7,col=(150,53,40))
    save("marker",g)
    for name,col in (("frost",(155,251,246)),("foam",(222,248,245))):
        g=Mesh()
        for i in range(32):
            a=i*pi/16
            def point(u):
                return cos(u)*.52,.01,sin(u)*.52
            if name=="frost" or i%8<6:
                g.tube("paint",point(a),point(a+pi/16),.013,5,col=col)
            if i%4==0:
                x,y,z=point(a)
                g.tube("paint",(x,y,z),(x*.69,r.uniform(.06,.16),z*.69),.017,4,col=col)
        save(name,g)
    write_motion(root)



FRAMES=270


def write_motion(root):
    import numpy as np
    from drop_soup_motion import local_matrix,matrix,quaternion,smooth
    from quarry_motion import blend
    from ushimo_motion import hands
    from motfile import load
    from foe_fidgets import motion_bytes

    parts=load(root.parent/"native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for t in range(FRAMES):
        throw=t<60
        sift=60<=t<120
        bow=120<=t<150
        lift=150<=t<195
        toss=195<=t<230
        npc=t<150
        s=smooth(t,0,14) if throw else smooth(t,60,75)
        if throw:
            up=smooth(t,16,37)
            rush=smooth(t,40,53)
            bend=s-up
        elif sift:
            up=smooth(t,84,115)
            bend=s-up
        elif bow:
            bend=smooth(t,120,132)-smooth(t,140,149)
        elif lift:
            up=smooth(t,167,194)
            bend=smooth(t,150,164)-up
        else:
            rush=smooth(t,195,220) if toss else smooth(t,230,258)
            bend=rush*.15
        world,targets={},{}
        for j,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2360],bend*.49 if not bow else 0.)
            tilt=0.
            if name=="spine": tilt=-(.69 if bow else .91)*bend-.055
            if name=="head": tilt=-.19-.09*bend
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                sign=np.sign(shoulder[2])
                if throw:
                    reach=26.+10.*bend+14.*rush
                    goal=(reach,55.-38.*bend+14.*up+16.*rush,sign*17.)
                elif sift:
                    goal=(22.+(17.+3.*sin(.57*t))*bend,53.-(41.+4.*sign)*bend,sign*11.)
                elif bow:
                    goal=(10.+21.*bend,55.-23.*bend,sign*14.)
                elif lift:
                    goal=(28.+11.*bend,62.-44.*bend+19.*up,sign*16.)
                elif toss:
                    goal=(28.+13.*rush,81.-13.*sin(pi*rush)+9.*rush,sign*16.)
                else:
                    goal=(22.+9.*rush,52.+27.*rush,sign*(12.-5.*rush))
                wrist=np.array(goal)
                if not npc: wrist[1]-=29.
                hands(b,named,shoulder,wrist,targets)
            if name in targets:
                local=targets[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if name=="pelvis" and not npc: key["p"][1]-=29.
            if rows[j] and rows[j][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[j].append(key)
    write(root/"magonojo.mot",motion_bytes(parts,rows))
