"""The cliff staff, storm, light, go board and east shrine door."""
import math
from random import Random

import numpy as np
from borders.mesh import Mesh
from court_frames import save, PROJECT, GOLD, BRONZE, RED
from petition_props import INK, IVORY
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from quarry_motion import blend
from ushimo_motion import hands
from camellia_props import skin


def box(g,x,X,y,Y,z,Z,c):
    g.box("ink",x,X,y,Y,z,Z,col=c,faces="nsewtb")


def line(g,a,b,w,c):
    g.tube("ink",a,b,w,8,col=c)


def door():
    g=Mesh()
    box(g,-.036,.05,0.,2.3,-.88,.88,INK)
    for z in [-.89,.89]:
        box(g,-.138,.04,0.,2.42,z-.062,z+.062,RED)
        for y in [.13,1.97,2.28]: box(g,-.145,.05,y,y+.043,z-.068,z+.068,BRONZE)
    box(g,-.145,.05,2.14,2.24,-1.,1.,RED)
    box(g,-.19,.05,2.245,2.34,-1.07,1.07,INK)
    box(g,-.26,.05,.005,.079,-.88,.88,BRONZE)
    # Inset sliding leaf and removable stop.
    leaf=Mesh()
    box(leaf,-.071,-.043,.05,2.14,-.824,.824,(229,188,126))
    for j in range(9):
        z=(j-4)*.203
        box(leaf,-.106,-.068,.05,2.14,z-.015,z+.015,INK)
    for j in range(9):
        y=.48+.204*j
        box(leaf,-.102,-.068,y,y+.032,-.825,.825,INK)
    box(leaf,-.112,-.066,.065,.49,-.825,.825,RED)
    box(leaf,-.14,-.099,.76,1.04,-.767,-.697,BRONZE)
    stop=Mesh()
    for z in [-.73,.73]:
        box(stop,-.207,-.12,.86,1.2,z-.06,z+.06,INK)
    box(stop,-.237,-.158,.91,1.056,-.951,.951,RED)
    for z in [-.76,.76,0.]:
        box(stop,-.254,-.231,.893,1.07,z-.075,z+.075,GOLD)
    box(stop,-.262,-.238,.661,.947,-.036,.036,IVORY)
    box(stop,-.267,-.26,.77,.909,-.011,.011,RED)
    return dict(frame=g,leaf=leaf,stop=stop)


def staff():
    g=Mesh()
    line(g,(0,0,-.803),(0,0,.777),.034,(94,46,29))
    for z,l in [(-.804,.071),(-.28,.02),(.26,.02),(.607,.033),(.695,.081)]:
        line(g,(0,0,z),(0,0,z+l),.038,GOLD)
    for i in [-1,1]:
        line(g,(0,0,.74),(0,i*.079,.83),.019,BRONZE)
        line(g,(0,i*.079,.83),(0,0,.92),.019,GOLD)
    skin(g,[(.75,0,0,.003,.003),(.83,0,0,.052,.068),(.914,0,0,.003,.003)],(76,192,185),k=6)
    return g


def weather():
    rain=Mesh()
    rng=Random(460)
    for _ in range(380):
        x,z,y=[rng.uniform(-3,3) for j in range(3)]
        d=rng.uniform(.077,.23)
        line(rain,(x,y,z),(x+.43*d,y+d,z+.19*d),.0017,(183,201,233))
    fx=dict(rain=rain)
    for key,palette in [('glass',[(26,14,38),(113,41,172),(178,88,252)]),
                        ('light',[(62,183,169),(255,210,96),(255,251,212)])]:
        g=Mesh()
        for j in range(5):
            a=j*math.tau/5
            pos=(.19*math.cos(a),-.17,.19*math.sin(a))
            for i in range(4):
                r=rng.uniform(.21,.5)
                p=(r*math.cos(a),pos[1]+rng.uniform(.093,.23),r*math.sin(a))
                line(g,pos,p,.004 if i%2 else .007,palette[i%3])
                pos=p
            x,y,z=pos
            skin(g,[(y-.17,x,z,.001,.001),(y-.089,x,z,.016,.018),(y+.053,x+.058,z,.001,.001)],
                 palette[j%3],True,k=4)
        fx[key]=g
    return fx


def board():
    g=Mesh()
    box(g,-.253,.253,0.,.168,-.253,.253,(162,78,31))
    box(g,-.274,.274,.168,.196,-.274,.274,(245,179,86))
    for i in range(-4,5):
        x=i*.06
        box(g,x-.004,x+.004,.195,.204,-.24,.24,INK)
        box(g,-.24,.24,.195,.204,x-.004,x+.004,INK)
    for x,z,s in [(-2,2,0),(-2,3,1),(-3,2,1),(0,1,0),(2,-2,0),(1,-2,1),(2,1,1)]:
        line(g,(.06*x,.204,.06*z),(.06*x,.223,.06*z),.026,IVORY if s else INK)
    stone=Mesh()
    line(stone,(0.,0.,0.),(0.,.024,0.),.032,INK)
    return dict(board=g,stone=stone)


def poses(parts,stone=False,paper=False):
    """Wrist targets in forward, vertical and lateral axes of the shared human rig."""
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for t in (range(176,207) if stone else range(270)):
        lift=smooth(t,0,32)
        fall=smooth(t,33,64)
        look=smooth(t,66,88)
        swing=smooth(t,89,125)-smooth(t,127,154)
        kneel=smooth(t,155,176)-smooth(t,177,196)
        ache=smooth(t,198,220)
        collapse=smooth(t,221,249)
        recover=smooth(t,250,269)
        low=1. if stone else fall if t<=88 else kneel+collapse
        bend=(.31*fall-.19*look if t<=88 else .14*kneel+.06-.24*swing-.27*ache+.85*collapse-.4*recover)
        reach=smooth(t,176,202) if stone else 0.
        if stone: bend=.2+(.04 if paper else .34)*reach
        world,targets={},{}
        for i,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2360],low)
            tilt=-bend if name=="spine" else (-.11-.16*look if t<=88 else -.15+.27*(ache-collapse)) if name=="head" else 0.
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                s=np.sign(shoulder[2])
                if paper:
                    target=[16+15*reach,26+18*reach,s*(14-6*reach)]
                elif stone:
                    target=[16+18*reach,26-7.5*reach,s*(14-10*reach)]
                elif t<=88:
                    target=[18+4*lift-5*fall+7*look,64+14*lift-58*fall+18*look,s*(9+4*fall-5*look)]
                elif t<=154:
                    target=[19+4*s+(2-2*s)*swing,56+35*swing+s*(8+5*swing),-3+s*2]
                else:
                    target=[16+8*smooth(t,176,197)-14*ache+16*collapse,61-35*kneel+10*smooth(t,176,197)-3*ache-55*collapse+10*recover,s*(14-6*ache+7*collapse)]
                hands(b,named,shoulder,np.array(target),targets)
            if name in targets:
                local=targets[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return rows


if __name__=="__main__":
    from foe_fidgets import motion_bytes
    from hoshi_roofs import write
    from motfile import load
    root=PROJECT/"resource/native_environment"
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    write(root/"torii_offer.mot",motion_bytes(parts,poses(parts)))
    write(root/"torii_place.mot",motion_bytes(parts,poses(parts,True)))
    for key,g in {**door(),**weather(),**board(),"staff":staff()}.items():
        save(root,"torii_"+key,g)
