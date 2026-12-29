"""The pulley boughs, cut leads and paper lanterns of Mountains' Cloak."""
from math import sin,cos,pi
from random import Random

import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import line
from payroll_props import box, plane, precise

INK=(56,35,29)
BRASS=(192,138,53)
WOOD=(109,71,42)
BARK=(75,46,29)
SISAL=(187,143,76)
SILK=(141,48,31)
PAPER=(255,207,112)
GLOW=(255,233,151)
TAU=pi*2


def panel(g,points,color):
    corners=[tuple(float(a)for a in x)for x in points]
    plane(g,corners,color)
    plane(g,corners[::-1],color)


def leaf(g,pos,length,angle,shade,bend=.028):
    p=np.array(pos)
    u=np.array([cos(angle),0.,sin(angle)])
    v=np.array([-sin(angle),0.,cos(angle)])
    for sign in (-1,1):
        a=p+u*length*.418+v*length*.205*sign
        b=p+u*length*.769+v*length*.193*sign
        tip=p+u*length+np.array([0.,bend,0.])
        panel(g,[p,a+np.array([0.,bend*.78,0.]),b,tip],shade)


def paper(dark=False):
    g=Mesh()
    profile=[(.039,-.182),(.099,-.164),(.14,-.129),(.147,.087),(.133,.124),(.092,.167),(.05,.174)]
    def p(j,i):
        r,y=profile[j]
        return (r*cos(i*TAU/24),y,r*sin(i*TAU/24))
    for i in range(24):
        for j in range(len(profile)-1):
            tone=(146,105,64) if dark else GLOW if j==2 else PAPER
            panel(g,[p(j,i),p(j,i+1),p(j+1,i+1),p(j+1,i)],tone)
            if i%3==0:line(g,p(j,i),p(j+1,i),.0029,SILK)
        for y in range(-11,10,3):
            ring=lambda j:(.148*cos(j*TAU/24),y*.01,.148*sin(j*TAU/24))
            line(g,ring(i),ring(i+1),.0021,(182,109,47))
        for y,r in ((.163,.093),(-.161,.099)):
            rim=lambda j:(r*cos(j*TAU/24),y,r*sin(j*TAU/24))
            line(g,rim(i),rim(i+1),.0136,INK)
        line(g,(0.,.172,0.),p(6,i),.028,INK)
    box(g,0.,-.194,0.,.059,.051,.059,BRASS)
    for i in range(-3,4):
        line(g,(0.,-.212,0.),(.009*i,-.31+.009*abs(i),sin(3*i)*.014),.005,SILK)
    return g


def ring(g,pt,d,r,shade):
    x,y,z=pt
    for j in range(32):
        a=j*TAU/32
        b=(j+1)*TAU/32
        line(g,(x+d*cos(a),y+d*sin(a),z),(x+d*cos(b),y+d*sin(b),z),r,shade)


def fork(point,socket,lead,oak=False):
    """The fork starts inside the measured trunk. The short lead runs down to the knot."""
    g=Mesh()
    a=np.array(point)
    c=np.array(socket)
    b=a*.42+c*.58+np.array([.016,.069,.013])
    line(g,a,b,.101 if oak else .078,BARK)
    line(g,b,c,.078 if oak else .048,WOOD)
    side=b+np.array([.482,.323,.318])
    line(g,b,side,.035,WOOD)
    x,y,z=c
    if oak:
        line(g,c,(x-.581,y-.026,z),.062,BARK)
        line(g,c,(x+.619,y+.041,z),.056,BARK)
    box(g,x,y-.152,z,.191,.207,.12,INK)
    ring(g,(x,y-.152,z+.047),.091,.017,BRASS)
    line(g,(x,y-.153,z-.1),(x,y-.153,z+.109),.018,BRASS)
    for j in range(4):
        ring(g,(x,y,z+j*.019),.075,.008,SISAL)
    if lead:
        tx,ty,tz=lead
        line(g,(x+.077,y-.153,z),(tx,ty,tz),.011,SISAL)
    return g


def wire():
    g=Mesh()
    line(g,(0.,0.,0.),(0.,1.,0.),.0085,INK)
    return g


def knot():
    g=Mesh()
    for y in (0.,.025,.05):
        ring(g,(0.,y,0.),.039,.015,BRASS)
    for side in (-1,1):
        line(g,(0.,0.,0.),(.059*side,-.208,0.),.013,SILK)
    return g


def staff():
    g=Mesh()
    line(g,(0.,-.626,0.),(.025,.714,.023),.023,(104,67,34))
    for j in range(-3,4):
        ring(g,(.011,j*.019,.011),.021,.005,(63,47,26))
    return g


def scrub():
    g=Mesh()
    r=Random(309)
    for i in range(21):
        a,radius=r.random()*TAU,r.uniform(.1,.521)
        p=(radius*cos(a),r.uniform(.183,.401),radius*sin(a)*.842)
        line(g,(.131*cos(a),-.133,.131*sin(a)),p,.014,WOOD)
        for j in range(9):
            phi=j*TAU/9
            leaf(g,p,r.uniform(.21,.4),phi,
                 r.choice(((53,86,43),(88,111,58),(77,114,53),(60,88,44))),r.uniform(-.024,.139))
    return g


def hole():
    g=Mesh()
    r=Random(328)
    # An irregular earthen lip broken by roots, with crumbling soil below it.
    layers=(.811,.768,.689,.576,.431,.283)
    radii=[]
    for j in range(48):
        t=j*TAU/48.
        radius=r.uniform(.951,1.06)/(abs(cos(t))**4+abs(sin(t))**4)**.25
        radii.append(radius)
    def point(i,j):
        theta=j*TAU/48.
        v=layers[i]*radii[j%48]
        return (v*cos(theta),.031+i*.0039,v*sin(theta))
    for i,shade in enumerate(((83,60,37),(64,43,23),(46,29,21),(30,21,17),(16,13,16))):
        for j in range(48):
            d=r.randint(-6,5)
            panel(g,[point(i,j),point(i,j+1),point(i+1,j+1),point(i+1,j)],
                  tuple(k+d for k in shade))
    g.tube("ink",(0.,.021,0.),(0.,.042,0.),.461,24,(10,9,10))
    for j in (0,4,11,19,27,29,31,40,46):
        x,y,z=point(0,j)
        prev=(x,.046,z)
        for step in range(r.randint(2,4)):
            x,z=x*.86+r.uniform(-.051,.051),z*.86+r.uniform(-.061,.061)
            p=(x,.068-step*.003,z)
            line(g,prev,p,.013-.003*step,(81-19*step,50-9*step,28-4*step))
            prev=p
    for j in range(35):
        x,y,z=point(1,r.randrange(48))
        leaf(g,(x,.052,z),r.uniform(.119,.22),TAU*r.random(),r.choice(((97,74,45),(136,106,41),(155,108,38))))
    for i in range(118):
        a=r.uniform(-.745,.745)
        b=r.choice([-1.,1.])*r.uniform(.746,.869)
        x,z=(a,b)if i%2 else(b,a)
        leaf(g,(x,.046,z),r.uniform(.092,.23),r.uniform(0,TAU),
             r.choice(((105,104,42),(94,119,64),(142,86,30),(154,116,63))),r.uniform(.01,.079))
    return g


def litter():
    g=Mesh()
    r=Random(307)
    for i in range(96):
        leaf(g,(r.uniform(-.684,.617),r.uniform(.055,.149),r.uniform(-.718,.646)),
             r.uniform(.092,.257),r.uniform(0.,TAU),r.choice(((143,89,44),(118,104,46),(90,86,48),(174,128,65))),r.uniform(-.016,.092))
    return g


def glade():
    g=Mesh()
    centers=[(-.069,-.134,-.014),(-.542,-.225,.161),(-1.208,-.211,.332),(-2.761,-.283,.575),(-3.668,-.208,.811),(-4.691,-.002,.995)]
    for start,end in zip(centers,centers[1:]):
        line(g,start,end,.009,SISAL)
    line(g,centers[-1],(-5.19,-1.21,1.207),.035,BARK)
    line(g,(-5.19,-1.21,1.207),(-5.52,-2.518,1.502),.046,BARK)
    return g


def blade():
    g=Mesh()
    box(g,0.,0.,0.,.03,.032,.176,BARK)
    box(g,0.,0.,.089,.091,.074,.013,BRASS)
    for x,side in ((0.,.008),(.012,.002)):
        line(g,(x,0.,.09),(x,.018,.452),side,(207,213,219))
        line(g,(x,.018,.45),(x,.043,.513),side,(237,235,215))
    return g


FORMS=dict(staff=staff,glade=glade,globe=paper,out=lambda:paper(True),wire=wire,knot=knot,scrub=scrub,pit=hole,leaves=litter,blade=blade,
           cedar=lambda:fork((.807,-.132,2.544),(0.,0.,0.),(.266,-1.043,-.076)),
           guide=lambda:fork((1.621,-.056,2.489),(0.,0.,0.),(.437,-1.096,-.184)),
           pine=lambda:fork((1.009,-.336,2.311),(0.,0.,0.),None,True))


def motions():
    # A short draw across the taut lead, a hand to an ear, and the
    # sisters' grip on the line. All positions are solved at the wrists.
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from foe_fidgets import motion_bytes
    from motfile import load
    from quarry_motion import blend
    from ushimo_motion import hands
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for frame in range(246):
        up=smooth(frame,0,26)
        draw=smooth(frame,25,52)
        away=smooth(frame,52,88)
        move=1.-away
        bend=move*(.11+.267*up)
        lead=[11.+move*(16.*up+4.*draw),64.+move*(23.*up-22.*draw),13.+move*(18.*up-32.*draw)]
        near=[10.+move*12.*up,65.+move*8.*up,-14.-move*4.*up]
        turn=.11
        if 94<=frame<165:
            hear=smooth(frame,97,145)
            bend=.047+hear*.082
            lead=[11.+hear*4.,64.+hear*27.,14.-hear*11.]
            turn=-.34*hear
        if frame>=165:
            bend=.145
            turn=-.07
            down=smooth(frame,178,221)
            lead=[23.,89.-12.*down,2.]
            near=[23.,80.-10.*down,-2.]
        world={}
        goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            k=blend(base,base,0.)
            if name in ("head","spine"):
                rotation=matrix(np.array([0.,0.,1.]),bend*.61 if name=="head"else -bend)
                if name=="head":rotation=rotation@matrix(np.array([0.,1.,0.]),turn)
                rot=(local_matrix(k)@p)[:3,:3]@rotation
                k["q"]=quaternion((rot@np.linalg.inv(p[:3,:3]))/np.array(k["s"])[:,None])
            if name.startswith("upper"):
                target=np.array(lead if name.endswith("F")else near)
                hands(b,named,(local_matrix(k)@p)[3,:3],target,goals)
            if name in goals:k["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            world[b["id"]]=local_matrix(k)@p
            rows[j].append(k)
    return motion_bytes(parts,rows)


def build(root):
    from hoshi_roofs import write
    write(root/"folktale_ropes.mot",motions())
    for key,make in FORMS.items():
        save(root,"folktale_"+key,precise(make()))


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
