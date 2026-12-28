"""Floating lanterns and the eclipse almanac outside the memorial hall."""
from math import cos, sin, pi
from borders.mesh import Mesh
from court_frames import save, PROJECT, BRONZE, GOLD, DARK
from stacks_props import WALNUT, CEDAR, box, line
from hoshi_roofs import write

ROOT=PROJECT/"resource/native_environment"
RED=(146,36,23)
CRIMSON=(188,57,15)
SUN=(253,153,49)
HONEY=(253,203,104)
IVORY=(252,242,192)


def float_light():
    a=Mesh()
    box(a,-.22,.22,-.024,.046,-.22,.22,WALNUT)
    box(a,-.211,.211,.041,.058,-.208,.208,RED)
    for z in (-.17,.17):
        box(a,-.205,.205,.054,.071,z-.023,z+.023,CEDAR)
    box(a,-.163,.163,.056,.095,-.163,.163,DARK)
    for x in (-.148,.148):
        for z in (-.148,.148):
            box(a,x-.015,x+.015,.064,.472,z-.015,z+.015,CEDAR)
            box(a,x-.018,x+.018,.416,.451,z-.018,z+.018,GOLD)
    for y,y1,col in ((.087,.128,SUN),(.128,.16,HONEY),(.16,.352,IVORY),(.352,.404,HONEY),(.404,.44,SUN)):
        a.box("silk",-.15,.15,y,y1,-.15,.15,s=.5,col=col)
    for u in (-.156,.156):
        box(a,-.164,.164,.430,.453,u-.009,u+.009,RED)
        box(a,u-.009,u+.009,.430,.453,-.164,.164,RED)
    # A dark vermilion feather on each paper panel. Lettering is never
    # mirrored or reused as a pseudo-font on the far side of the lake.
    for side in (-.159,.159):
        for j in (False,True):
            def xy(x,y):return (side,y,x) if j else (x,y,side)
            line(a,xy(-.059,.17),xy(.052,.35),.009,CRIMSON)
            for i in range(3):
                h=.197+i*.042
                x=-.04+.026*i
                line(a,xy(x,h),xy(x+.067-i*.01,h+.023),.011,RED)
                line(a,xy(x-.003,h+.009),xy(x-.028,h+.072),.011,RED)
    return a


def calendar():
    a=Mesh()
    a.box("silk",-.57,.57,.58,1.735,-.024,.012,s=1.4,col=IVORY)
    for x in (-.591,.591):
        box(a,x-.042,x+.042,.0,1.856,-.05,.045,WALNUT)
        box(a,x-.052,x+.052,.0,.115,-.18,.159,DARK)
        for y in (.64,1.7):box(a,x-.048,x+.048,y-.031,y+.031,-.056,.051,GOLD)
    for y in (.57,1.755):box(a,-.68,.68,y-.033,y+.034,-.062,.052,CEDAR)
    box(a,-.48,.48,1.03,1.612,-.038,-.024,(39,43,65))
    def disc(x,y,z,r,color):
        a.tube("ink",(x,y,z),(x,y,z-.009),r,36,col=color)
    for idx in (-1,0,1):
        x=idx*.308
        disc(x,1.334,-.048,.13,GOLD)
        disc(x,1.334,-.061,.115,SUN)
        disc(x+idx*.084,1.334,-.072,.11,(28,30,45))
    for i in range(15):
        x=(i-7)*.061
        for j in range(3):
            h=.94-.112*j
            box(a,x-.016,x+.016,h-.035,h+.018,-.041,-.024,RED if i==7 else DARK)
    for y in (.65,.98):box(a,-.497,.497,y-.006,y+.006,-.045,-.024,BRONZE)
    return a


def lamp_motion():
    """A low, level release. Keep the open top clear of the bowed head."""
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
        sit=smooth(t,0,30)
        reach=smooth(t,23,62)
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2360],sit)
            tilt={"spine":-.08-.611*reach,"head":-.26+.053*reach}.get(n)
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                p=np.array([25.+5.*sit+13.*reach,59.-21.*sit-24.*reach,np.sign(shoulder[2])*12.55])
                hands(b,named,shoulder,p,goals)
            if n in goals:
                local=goals[n]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
        min_y=min(world[named[k]["id"]][3,1] for k in ("footN","footF"))
        rows[0][-1]["p"][1]+=max(0.,5.4-min_y)
    return motion_bytes(parts,rows)


def art():
    write(ROOT/"memorial_offer.mot",lamp_motion())
    save(ROOT,"memorial_float",float_light())
    save(ROOT,"memorial_almanac",calendar())
    p=ROOT/"memorial_float.pm"
    lines=p.read_bytes().splitlines(keepends=True)
    write(p,b"".join(row.replace(b"0xff000000",b"0xff710000") if b'"silk"' in row else row for row in lines))


if __name__=="__main__":art()
