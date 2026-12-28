"""The Council's lockbox for the scroll retrieved at Mitsuhide's torii."""
from borders.mesh import Mesh
from court_frames import PROJECT, save, BRONZE, GOLD
from stacks_props import box, line, CEDAR, WALNUT, BLACK, JADE

ROOT=PROJECT/"resource/native_environment"
LACQUER=(119,23,16)
RUBY=(179,51,26)


def casket():
    g=Mesh()
    for x in (-.379,.379):
        for z in (-.173,.173):
            box(g,x-.042,x+.042,0.,.272,z-.034,z+.034,BLACK)
            box(g,x-.044,x+.044,.019,.061,z-.037,z+.037,BRONZE)
        box(g,x-.027,x+.027,.174,.21,-.158,.158,WALNUT)
    box(g,-.474,.474,.25,.29,-.253,.253,WALNUT)
    box(g,-.493,.493,.288,.309,-.267,.267,CEDAR)
    # Dark red lacquer inside, gilt corner strapping, a single central clasp.
    box(g,-.448,.448,.31,.341,-.21,.21,BLACK)
    box(g,-.406,.406,.34,.352,-.172,.172,LACQUER)
    for z in (-.191,.191):
        box(g,-.448,.448,.33,.528,z-.018,z+.018,LACQUER)
        box(g,-.451,.451,.515,.534,z-.02,z+.02,BRONZE)
        for x in (-.325,.325):
            box(g,x-.025,x+.025,.321,.53,z-.031,z+.031,BRONZE)
            for y in (.37,.46):
                line(g,(x,y,z-.036),(x,y,z+.036),.011,GOLD)
    for x in (-.427,.427):
        box(g,x-.021,x+.021,.335,.529,-.18,.18,LACQUER)
        box(g,x-.023,x+.023,.515,.534,-.174,.174,BRONZE)
    box(g,-.065,.065,.369,.48,-.238,-.207,BRONZE)
    box(g,-.043,.043,.378,.469,-.246,-.231,BLACK)
    for x in (-.326,.326):
        line(g,(x-.041,.538,.21),(x+.041,.538,.21),.017,GOLD)
    return g


def lid():
    # Local origin is the hinge at the back edge.
    g=Mesh()
    box(g,-.455,.455,.0,.058,-.426,.0,LACQUER)
    box(g,-.44,.44,.056,.069,-.415,-.013,RUBY)
    for x in (-.325,.325):
        box(g,x-.026,x+.026,.027,.084,-.43,.003,BRONZE)
        for z in (-.05,-.38):line(g,(x,.081,z),(x,.098,z),.011,GOLD)
    for z in (-.385,-.05):box(g,-.287,.287,.068,.082,z-.005,z+.005,GOLD)
    box(g,-.052,.052,-.077,.063,-.448,-.425,GOLD)
    line(g,(0.,-.041,-.444),(0.,-.041,-.457),.02,BLACK)
    return g


def latch():
    g=Mesh()
    for x in (-.046,.046):
        line(g,(x,.0,0.),(x,.047,0.),.009,BRONZE)
        line(g,(x,.047,0.),(.0,.067,0.),.009,BRONZE)
    box(g,-.064,.064,-.047,.02,-.026,.026,GOLD)
    line(g,(0.,-.009,-.028),(0.,-.009,-.034),.012,JADE)
    return g


def recovery(latch=False):
    """Keep both feet anchored, then bend to reach the tied scroll on the snow."""
    import numpy as np
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from quarry_motion import blend
    from motfile import load
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for t in range(64):
        sit=1. if latch else smooth(t,0,30)
        reach=.06 if latch else smooth(t,23,62)
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2360],sit)
            tilt={"spine":-.12-.92*reach,"head":-.21+.134*reach}.get(n)
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                sign=np.sign(shoulder[2])
                p=np.array([23.+6.*sit+10.*reach,60.-24.*sit-31.*reach,sign*11.])
                if latch:
                    # Clear the rim, lower the lid, meet over the clasp and withdraw.
                    up=smooth(t,0,9)
                    hold=smooth(t,24,33)
                    back=smooth(t,39,59)
                    p=np.array([29.-7.5*hold-7.*back,34.+18.*up-18.*hold-4.*back,
                                sign*(11.-7.*hold+5.*back)])
                hands(b,named,shoulder,p,goals)
            if n in goals:
                local=goals[n]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
        min_y=min(world[named[k]["id"]][3,1] for k in ("footN","footF"))
        rows[0][-1]["p"][1]+=max(0.,5.4-min_y)
    return motion_bytes(parts,rows)


def art():
    for name,model in (("case",casket()),("lid",lid()),("latch",latch())):
        save(ROOT,"consumer_"+name,model)
    # The carriers also appear in free roam. Give the fire its own glowing
    # material so no scene changes the daylight procession's shared mesh.
    from hoshi_roofs import write
    write(ROOT/"consumer_kneel.mot",recovery())
    write(ROOT/"consumer_secure.mot",recovery(True))
    source=(ROOT/"mitsuhide_flame.pm").read_bytes()
    assert b"0xff000000" in source
    write(ROOT/"consumer_wick.pm",source.replace(b"0xff000000",b"0xff6e0000"))


if __name__=="__main__":art()
