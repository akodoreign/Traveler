"""Sadahisa's desk and the recovered handwriting, on Treaty City's original street."""
import json
import sys
import uuid
from pathlib import Path
from borders.mesh import Mesh
from court_frames import PROJECT, save, BRONZE, GOLD, RED, DARK, CREAM
from envoy_props import wall, TAN, PINE
from stacks_props import IVORY, INK, JADE, BLACK, WALNUT, line, box
from hoshi_roofs import write

ROOT=PROJECT/"resource/native_environment"


def floor():
    import playbot
    name="tmp/study_"+uuid.uuid4().hex+".bw"
    steps=["wait 2400","evalf "+str(Path(__file__).resolve().with_name("historian_floor.sk")),"wait 650"]
    _,late=playbot._launch("study_floor","M296",12,15,steps,vars_="G673",lead="P104",lv="41",
                           quiet=True,hidden=True,fast=True,extra=["historyfloor "+name],secs=65)
    f=Path(playbot.TOOL)/name
    if late or not f.exists():raise RuntimeError("Check study_floor")
    write(PROJECT/"data/mapdata/M629.bw",f.read_bytes())
    f.unlink()


def table(g):
    for x in (7.16,8.84):
        for z in (9.94,10.61):
            box(g,x-.054,x+.054,1.,1.3,z-.047,z+.047,BLACK)
            box(g,x-.058,x+.058,1.05,1.087,z-.051,z+.051,BRONZE)
    for i,(y,col) in enumerate(((1.27,BLACK),(1.299,TAN),(1.309,WALNUT))):
        box(g,7.,9.,y,(1.299,1.309,1.349)[i],9.8,10.75,col)
    # Empty hands. The tied rolls along the left side are the other records.
    for j,c in enumerate([JADE,RED,BLACK]):
        x=7.14+.165*j
        for z,y,w,t in ((.32,.06,.058,IVORY),(.30,.066,.071,c),(.027,.066,.079,GOLD)):
            line(g,(x,1.35+y,10.28-z),(x,1.35+y,10.28+z),w,t)
    box(g,8.57,8.86,1.35,1.409,10.29,10.635,BLACK)
    box(g,8.6,8.83,1.41,1.422,10.326,10.564,INK)
    line(g,(8.417,1.371,10.41),(8.924,1.371,10.057),.018,TAN)
    line(g,(8.924,1.371,10.057),(8.992,1.368,10.009),.024,BLACK)
    # A few escaped drops of ink fall off the edge toward the board.
    for x,z,s in ((8.775,9.952,.044),(8.821,9.973,.029),(8.751,9.911,.018)):
        line(g,(x,1.35,z),(x,1.355,z),s,INK)
    for x,z,s in ((9.102,9.771,.083),(9.235,9.739,.031),(9.8,9.2,.032),
                  (10.508,8.67,.044),(11.312,7.814,.027),(11.67,7.511,.052)):
        line(g,(x,1.018,z),(x,1.024,z),s,INK)


def study():
    g=Mesh()
    g.box("board",2.5,15.5,.843,1.,3.48,12.925,s=4)
    for x in (2.51,15.29):
        g.box("silk",x,x+.21,1.,4.42,3.5,12.9,col=CREAM)
        for z in (3.5,6.82,9.36,12.61):
            box(g,x-.047,x+.25,1.,4.52,z,z+.14,WALNUT)
        box(g,x-.078,x+.265,4.41,4.56,3.5,12.86,DARK)
    for i in range(3):
        wall(g,2.744+4.16*i,6.9+4.16*i,12.692)
    for i in range(4):
        for j in (0,1):
            x=4.8+2.036*i
            z=8.147+2.078*j
            g.box("mat",x+.054,x+2.031,.999,1.016,z,z+2.074,s=3)
            box(g,x,x+.052,.999,1.018,z,z+2.074,PINE)
    # Boards either side of one short plank. An inset of dark timber below.
    for i in range(9):
        z=4.022+i*.473
        end=11.565 if i==5 else 15.183
        for a,b in [(2.885,end)]+([(13.437,15.183)] if i==5 else []):
            g.box("board",a,b,.988,1.016,z,min(z+.461,8.133),s=2.45,col=(227-i%2*19,186,162))
            for x in [a+.064,b-.064]:
                for u in [.061,.4]:
                    line(g,(x,1.016,z+u),(x,1.02,z+u),.012,INK)
    box(g,11.565,13.437,1.003,1.014,6.382,6.856,(31,22,28))
    for x in (11.615,13.372):
        box(g,x-.041,x+.041,1.014,1.022,6.393,6.841,DARK)
    # Southern cedar threshold and the striped keeper's mat.
    for a,b in ((2.725,7.987),(10.013,15.319)):
        box(g,a,b,1.,1.14,3.417,3.819,BLACK)
    for x in (7.874,10.033):
        box(g,x,x+.105,1.,1.59,3.417,3.819,WALNUT)
        box(g,x-.014,x+.119,1.53,1.593,3.393,3.846,BRONZE)
    for i in range(5):
        z=3.491+i*.12
        box(g,7.979,10.033,1.,1.018,z,z+.119,(RED,GOLD,BLACK,GOLD,RED)[i])
    table(g)
    return g


def board():
    g=Mesh()
    g.box("board",-.921,.921,.001,.054,-.216,.217,s=1.62,col=(216,178,144))
    for x in (-.847,.847):
        for z in (-.152,.152):
            line(g,(x,.054,z),(x,.061,z),.014,INK)
    # Gouge in the rim nearest the loose nail.
    for i in range(5):
        x=-.84+.073*i
        line(g,(x,.056,-.196),(x+.067,.056,-.106-i*.021),.007,DARK)
    return g


def script(g,u,v):
    for left,bottom,right,top in (
        (-.045,.049,-.026,.098),(-.039,.089,.019,.108),(.031,.116,.048,.083),
        (.032,.083,.002,.063),(-.025,.046,.039,.058),(.002,.087,.014,.006),
        (.01,.024,-.022,.01),(-.042,-.052,.034,-.026),(-.007,-.023,-.025,-.109),
        (-.018,-.073,.01,-.063),(-.021,-.104,.02,-.092),(.024,-.043,.04,-.117)):
        line(g,(u+left,v+bottom,-.009),(u+right,v+top,-.009),.0055,INK)
    box(g,u+.044,u+.073,v-.151,v-.119,-.008,0.,RED)


def label():
    g=Mesh()
    # White Snow. The two trailing brush strokes and small seal repeat on the scroll.
    box(g,-.025,.025,0.,.85,.027,.059,WALNUT)
    box(g,-.11,.11,.332,.812,0.,.026,TAN)
    box(g,-.091,.091,.354,.791,-.004,.004,IVORY)
    script(g,0.,.592)
    line(g,(0.,.732,-.013),(0.,.734,.066),.014,BRONZE)
    return g


def roll():
    g=Mesh()
    for x in (-.297,.297):
        line(g,(x,-.251,0.),(x,.25,0.),.017,GOLD)
        line(g,(x,-.213,0.),(x,.213,0.),.033,JADE)
    box(g,-.289,.289,-.196,.196,-.004,.004,IVORY)
    for y in (-.179,.176):box(g,-.29,.29,y-.006,y+.006,-.009,-.004,BRONZE)
    for j in range(6):
        for i in range(7-j%2):
            x=-.228+j*.054
            y=.144-i*.041
            line(g,(x,y,-.01),(x+.013*(1+i%2),y-.01,-.01),.005,INK)
            if i%3:line(g,(x+.01,y-.01,-.01),(x+.003,y-.024,-.01),.004,INK)
    script(g,.166,.014)
    return g


def folded():
    g=Mesh()
    line(g,(-.348,0.,0.),(.348,0.,0.),.02,GOLD)
    line(g,(-.297,0.,0.),(.297,0.,0.),.057,JADE)
    line(g,(-.274,0.,0.),(.274,0.,0.),.059,IVORY)
    line(g,(-.017,0.,0.),(.017,0.,0.),.061,RED)
    return g


def slumped():
    from drop_soup_motion import local_matrix, matrix, quaternion
    from quarry_motion import blend
    from motfile import load
    from drop_soup_motion import aim, unit
    from foe_fidgets import motion_bytes
    import numpy as np
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    world,goals={},{}
    for i,b in enumerate(parts):
        n=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        key=blend(b["keys"][2360],b["keys"][2360],0.)
        tilt={"spine":-.879,"neck":-.172,"head":-.19}.get(n)
        if tilt:
            w=(local_matrix(key)@parent)[:3,:3]
            local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
            key["q"]=quaternion(local/np.array(key["s"])[:,None])
        if n.startswith("upper"):
            shoulder=(local_matrix(key)@parent)[3,:3]
            sign=np.sign(shoulder[2])
            # The table supports both sleeves, so solve each elbow to the
            # outside rather than letting the forearm hang through its top.
            a=named["fore"+n[-1]]
            w=named["hand"+n[-1]]
            goal=np.array([52.+sign*4.,28.5,sign*14.])
            axis=unit(goal-shoulder)
            length=np.linalg.norm(goal-shoulder)
            u=np.linalg.norm(a["bind"][3,:3]-b["bind"][3,:3])
            v=np.linalg.norm(w["bind"][3,:3]-a["bind"][3,:3])
            length=min(length,u+v-.01)
            along=(u*u+length*length-v*v)/(2.*length)
            pole=np.array([0.,.023,sign])
            elbow=shoulder+axis*along+unit(pole-axis*(pole@axis))*np.sqrt(u*u-along*along)
            goals[n]=aim(b,a,shoulder,elbow)
            goals[a["name"]]=aim(a,w,elbow,shoulder+axis*length)
        if n in goals:
            local=goals[n]@np.linalg.inv(parent)
            key["q"]=quaternion(local[:3,:3])
        world[b["id"]]=local_matrix(key)@parent
        rows[i].extend([key,key])
    return motion_bytes(parts,rows)


def lifting():
    """Kneel, fit the two hands at the scratched end and roll the board over."""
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
            tilt={"spine":-.12-.92*reach,"head":-.21+.134*reach}.get(n)
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                sign=np.sign(shoulder[2])
                p=np.array([23.+6.*sit+12.*reach,60.-24.*sit-27.*reach,sign*12.])
                hands(b,named,shoulder,p,goals)
            if n in goals:
                local=goals[n]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
        min_y=min(world[named[k]["id"]][3,1] for k in ("footN","footF"))
        rows[0][-1]["p"][1]+=max(0.,5.4-min_y)-29.
    return motion_bytes(parts,rows)


def art():
    for k,m in (("room",study()),("board",board()),("tag",label()),("letter",roll()),("roll",folded())):
        save(ROOT,"scholar_"+k,m)
    write(ROOT/"scholar_sadahisa.mot",slumped())
    write(ROOT/"scholar_lift.mot",lifting())
    obj=[["stacks_bay"+str(i),x,1.,12.219,1.,0.] for i,x in enumerate((4.,6.,12.,14.))]
    obj.extend(["hoshi_andon",x,1.,z,.83,0.] for x,z in ((3.31,4.46),(14.69,4.46),(10.47,12.08),(6.85,11.34)))
    row=dict(terrain="scholar_room",hideStockScenery=True,placements=obj)
    write(ROOT/"rows/M629.json",(json.dumps(row,indent=2)+"\n").encode())


if __name__=="__main__":
    art()
    if "--floor" in sys.argv:floor()
