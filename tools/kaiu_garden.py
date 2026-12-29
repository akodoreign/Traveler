"""The artists' demonstration, using the original Winter Court silk and field rig."""
from pathlib import Path
from math import pi,sin,cos
import numpy as np

from borders.mesh import Mesh
from court_frames import save
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands

ROOT=Path(__file__).resolve().parents[1]/"_tools/rpgcobo-tool/project/resource"


def scroll():
    g=Mesh()
    for w,h,z,c in [(.46,.327,.001,(31,59,64)),(.436,.302,-.005,(218,175,78)),(.427,.292,-.009,(255,236,199))]:
        g.box("ink",-w,w,-h,h,z,z+.002,col=c,faces="nsewtb")
    g.quad("wall",[(-.413,.258,-.013),(.413,.258,-.013),(.413,-.258,-.013),(-.413,-.258,-.013)])
    for side in (-1,1):
        x=.456*side
        g.tube("ink",(x,-.354,0.),(x,.354,0.),.022,10,col=(97,39,23))
        for y in (-.341,.341):
            g.tube("ink",(x,y-.014,0.),(x,y+.014,0.),.025,10,col=(245,180,61))
    return g


def facet(g,tri,c):
    g.tris("ink",tri,[(0,1,2)],[(0,0),(1,0),(1,1)],c)
    g.tris("ink",tri,[(0,2,1)],[(0,0),(1,0),(1,1)],c)


def crane(wall):
    # Double-sided facets. Tail and folded neck meet at a hollow diamond.
    g=Mesh()
    ink,fold,light=((23,68,151),(48,136,215),(191,237,255)) if wall else (
                    (149,21,36),(226,46,27),(255,188,85))
    x=-1 if wall else 1
    a=(-.088*x,.068,0.)
    b=(.09*x,.071,0.)
    top=(0.,.156,0.)
    bottom=(0.,.0,0.)
    for sign in (-1,1):
        w=(0.,.085,.054*sign)
        u=(.002*x,.202,.235*sign)
        v=(-.117*x,.212,.242*sign)
        for p,q,c in ((a,top,light),(top,b,fold),(bottom,a,ink),(b,bottom,fold)):
            facet(g,[w,p,q],c)
        facet(g,[a,w,v],light)
        facet(g,[v,w,u],fold)
        facet(g,[w,b,u],ink)
        facet(g,[a,w,(-.24*x,.202,0.)],fold)
        head=(.176*x,.24,0.)
        jaw=(.148*x,.198,.012*sign)
        eye=(.19*x,.227,.006*sign)
        facet(g,[w,b,jaw],light)
        facet(g,[w,jaw,head],fold)
        facet(g,[head,eye,jaw],ink)
        facet(g,[jaw,eye,(.225*x,.148,0.)],(247,185,64))
        g.tube("ink",(.166*x,.218,.009*sign),(.166*x,.218,.012*sign),.006,5,col=(24,16,12))
    return g


def wand():
    # Thin bamboo handles keep the paper away from the performer's fingers.
    g=Mesh()
    g.tube("ink",(0.,-.143,0.),(0.,.022,0.),.011,8,col=(99,43,19))
    for y in (-.14,-.035):
        g.tube("ink",(0.,y,0.),(0.,y+.012,0.),.014,8,col=(222,163,57))
    return g


def flame():
    # Layered spires of coloured paper, flickering separately above the second bird.
    g=Mesh()
    for radius,h,x,y,z,c in ((.069,.206,.026,.0,.01,(239,41,8)),(.048,.153,-.021,.0,-.021,(255,134,12)),
                             (.022,.092,.01,.0,-.061,(255,240,119))):
        ring=[(r*radius*cos(i*pi/4.),y+dy,z+r*radius*sin(i*pi/4.))
              for r,dy in ((.47,.0),(1.,.044),(.44,h*.7)) for i in range(8)]
        for i in range(8):
            j=(i+1)%8
            for k in (0,8):
                g.quad("ink",[ring[i+k],ring[i+k+8],ring[j+k+8],ring[j+k]],col=c)
            facet(g,[ring[i+16],(x,y+h,z),ring[j+16]],c)
    return g


def tracks(parts):
    named={b["name"]:b for b in parts}
    out=[[] for _ in parts]
    # The first 210 frames run at 24 fps. The final 60 open Yutaka's scroll.
    for t in range(270):
        fold=smooth(t,0,17)
        left=smooth(t,12,32)-smooth(t,76,96)
        right=smooth(t,83,102)-smooth(t,138,149)
        raid=smooth(t,138,151)-smooth(t,151,166)
        burn=smooth(t,159,181)
        show=smooth(t,210,231)
        world,target={},{}
        for i,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            slope=0.
            if name=="spine": slope=-(.06+.09*raid+.04*sin(.105*t))
            if name=="head": slope=-(.1+.12*raid+.055*sin(.18*t))
            if slope:
                rot=(local_matrix(key)@parent)[:3,:3]
                local=rot@matrix(np.array([0.,0.,1.]),slope)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                sign=np.sign(shoulder[2])
                if t>=210:
                    goal=(21.+3.*show,70.+10.*show,sign*(8.+21.*show))
                elif sign>0:
                    goal=(20.+3.*left+5.*raid,67.+7.*fold+14.*left+6.*raid,
                          10.+13.*fold-19.*raid)
                else:
                    goal=(20.+6.*right-5.*burn,67.+7.*fold+13.*right-7.*burn,
                          -10.-13.*fold-4.*burn)
                hands(b,named,shoulder,np.array(goal),target)
            if name in target:
                local=target[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if out[i] and out[i][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            out[i].append(key)
    return out


def build(root=ROOT):
    env=root/"native_environment"
    parts=load(root/"native_chara/town.mot")["parts"]
    write(env/"kaiu_garden.mot",motion_bytes(parts,tracks(parts)))
    for name,g in (("sketch",scroll()),("blue",crane(True)),("red",crane(False)),("flame",flame()),("wand",wand())):
        save(env,"kaiu_"+name,g)


if __name__=="__main__": build()
