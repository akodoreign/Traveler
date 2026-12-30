"""Fit an oil receiver to the little forest lantern already standing in M203."""
from math import pi,sin,cos
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box, plane, precise
from quarry_motion import blend
from sariko_art import stroke,taper
from ushimo_motion import hands

METAL=(83,60,36)
EDGE=(192,133,61)
INK=(46,37,30)
EARTH=(154,82,44)
FLAX=(246,197,102)


def lamp(lit):
    g=Mesh()
    # The housing sits in the 20 cm band between the lower lip and cap.
    color=(250,180,69) if lit else (57,57,52)
    box(g,0.,.0,0.,.174,.176,.176,color)
    for i in (-1,1):
        box(g,0.,i*.084,0.,.188,.012,.184,METAL)
        for j in (-1,1):
            box(g,i*.087,0.,j*.087,.011,.168,.012,INK)
        box(g,0.,0.,i*.089,.007,.157,.004,METAL)
        box(g,i*.088,.0,0.,.004,.158,.007,METAL)
    for y in (-.05,.05):
        box(g,.0,y,0.,.18,.004,.18,METAL)
    # A bronze pan with a lip, a wick and a bridge extending from the post.
    box(g,-.184,-.07,.002,.218,.016,.043,METAL)
    line(g,(-.083,-.122,.0),(-.266,-.072,.0),.007,EDGE)
    x=-.301
    g.tube('ink',(x,-.063,.0),(x,-.043,.0),.053,18,METAL)
    g.tube('ink',(x,-.043,.0),(x,-.037,.0),.053,18,EDGE)
    g.tube('ink',(x,-.037,.0),(x,-.036,.0),.045,18,(77,45,23))
    line(g,(x,-.036,.0),(x,-.017,.0),.005,(206,178,122))
    return g


def bottle():
    g=Mesh()
    g.tube('ink',(0,-.038,0),(0,.026,0),.042,18,EARTH)
    taper(g,.026,.05,.042,.042,.017,.017,(198,123,64))
    for y in (-.031,.018):
        g.tube('ink',(0.,y,0.),(0.,y+.006,0.),.043,18,FLAX)
    g.tube('ink',(0.,.05,0.),(.035,.079,0.),.016,12,EARTH)
    g.tube('ink',(.035,.079,0.),(.045,.087,0.),.019,12,EDGE)
    g.tube('ink',(.044,.078,0.),(.046,.088,0.),.010,12,INK)
    return g


def stream():
    g=Mesh()
    line(g,(0.,0.,0.),(0.,0.,1.),.0025,(234,165,63))
    return g


def fire():
    g=Mesh()
    taper(g,0.,.025,.007,.009,.019,.017,(255,115,24))
    taper(g,.025,.075,.019,.017,.0006,.0005,(255,209,98))
    g.tube('ink',(-.011,.005,-.004),(-.014,.033,-.005),.008,11,(255,238,149))
    return g


def sparks():
    g=Mesh()
    for i in range(14):
        a=i*pi*2/14
        h=.035+.012*(i%5)
        p=np.array((.046*cos(a),h,.044*sin(a)))
        line(g,p,p*1.2,.0014,(255,214,117))
    return g


def tool(iron):
    g=Mesh()
    if iron:
        stroke(g,[(-.037,.005,.0),(.033,.005,.0),(.033,-.017,.0),(-.008,-.021,.0)],(103,111,119),.007)
    else:
        for i in range(5):
            a,b=i*2*pi/5,(i+1)*2*pi/5
            p=lambda t:(.028*cos(t),.007*sin(t*3.),.023*sin(t))
            for h in (.011,-.013):
                plane(g,[p(a),p(b),(.012,h,-.004)],(100+i*9,94+i*7,89+i*8))
    return g


def strike():
    # Bring the earthen bottle up, tip and withdraw. The flint is held
    # over the wick. Her other hand draws steel sharply across its edge.
    parts=load(PROJECT/'resource/native_chara/town.mot')['parts']
    named={b['name']:b for b in parts}
    rows=[[] for b in parts]
    for i in range(212):
        raise_=smooth(i,0,38)-smooth(i,84,118)
        tap=smooth(i,111,138)-smooth(i,163,194)
        draw=smooth(i,138,144)-smooth(i,144,158)
        nod=.105+.169*raise_+.318*tap+.064*smooth(i,180,211)
        arm=(18.+12.*raise_+16.*tap,57.+9.*raise_-7.*tap,9.-5.8*raise_-4.6*tap)
        near=(18.+4.*raise_+19.*tap,57.+1.*raise_-7.*tap+9.*draw,-10.+2.*raise_+11.*tap)
        world={};goals={}
        for j,b in enumerate(parts):
            parent=world.get(b['parent'],np.eye(4))
            name=b['name']
            key=blend(b['keys'][2186],b['keys'][2186],0.)
            tilt={'spine':-nod,'head':-.126-.112*raise_-.151*tap}.get(name,0.)
            if tilt:
                rot=(local_matrix(key)@parent)[:3,:3]@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key['q']=quaternion(rot/np.array(key['s'])[:,None])
            if name.startswith('upper'):
                target=np.array(arm if name[-1]=='F' else near)
                hands(b,named,(local_matrix(key)@parent)[3,:3],target,goals)
            if name in goals:key['q']=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
            if rows[j] and rows[j][-1]['q']@key['q']<0:key['q']=-key['q']
            rows[j].append(key)
            world[b['id']]=local_matrix(key)@parent
    return motion_bytes(parts,rows)


ART={'dry':lambda:lamp(False),'lit':lambda:lamp(True),'stream':stream,'oil':bottle,
     'fire':fire,'sparks':sparks,'flint':lambda:tool(False),'steel':lambda:tool(True)}


def files():
    return ['hana_lamp.mot']+['hana_'+tag+ext for tag in ART for ext in ('.mdl','.pm')]


def build(root):
    for tag,make in ART.items():
        save(root,'hana_'+tag,precise(make()))
    write(root/'hana_lamp.mot',strike())


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
