"""Build the temple desks, folding screens, book and calligraphy motion."""
from math import sin,cos,pi
from pathlib import Path
import json
import sys
import uuid

import numpy as np
from borders.mesh import Mesh
from court_frames import save,PROJECT,GOLD,BRONZE,RED,DARK,CHESTNUT
from drop_soup_motion import local_matrix,matrix,quaternion
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from quarry_motion import blend
from stacks_props import INDIGO,IVORY,INK,JADE,BLACK,WALNUT,line,box
from ushimo_motion import hands

PAPER=(238,225,183)
BLACKRED=(102,23,21)
ORANGE=(219,86,31)


def hall():
    a=Mesh()
    a.box("board",2.,18.,.82,1.,3.,14.3,s=4)
    for x in (2.,17.76):
        a.box("silk",x,x+.24,1.,4.53,3.,14.5,col=PAPER)
        for z in range(3,15,2):box(a,x-.052,x+.292,1.,4.57,z,z+.157,DARK)
        box(a,x-.057,x+.296,4.48,4.68,3.,14.5,WALNUT)
    for x in (2.25,10.):
        a.box("silk",x,x+7.75,1.,4.52,14.,14.22,col=PAPER)
        for j in range(16):
            w=x+.5*j
            box(a,w,w+.031,1.,4.44,13.938,14.,CHESTNUT)
        for h in (1.,1.25,1.8,2.3,2.8,3.3,3.8,4.25):
            box(a,x,x+7.77,h,h+.043,13.89,13.937,WALNUT)
        a.box("mat",x+.48,x+7.25,1.,1.018,8.52,13.59,s=3)
    for x in (2.,6.,10.,14.,17.86):
        box(a,x-.158,x+.158,1.,4.56,13.6,14.23,BLACKRED)
        box(a,x-.19,x+.19,4.03,4.26,13.54,14.28,GOLD)
    for x in (4.,7.,10.,13.,16.):
        # Hanging temple silks and a gilded sun behind the cliff path.
        box(a,x-.74,x+.74,2.11,4.27,13.43,13.5,BLACKRED)
        for s in (-1.,1.):box(a,x+.67*s-.014,x+.67*s+.014,2.16,4.26,13.414,13.43,GOLD)
        for h in [2.11,4.29]:line(a,(x-.84,h,13.4),(x+.84,h,13.4),.04,GOLD)
        a.tube("ink",(x,3.42,13.37),(x,3.42,13.419),.425,24,col=GOLD)
        for j in range(3):
            t=2.38+.232*j
            for i in range(24):
                u,v=i/24,(i+1)/24
                wave=lambda k:(x-.52+1.04*k,t+.14*sin(4*pi*k+.8*j),13.313)
                line(a,wave(u),wave(v),.024,IVORY)
    box(a,1.97,18.03,4.44,4.68,13.43,14.36,DARK)
    # A runner turns east from the door between the two lanterns.
    for x,z,w,d in ((10.,6.41,7.63,.97),(10.,4.38,1.23,1.11)):
        for j,c in enumerate([BRONZE,BLACKRED,GOLD,(118,32,24)]):
            f=j*.052
            box(a,x-w+f,x+w-f,1.,1.01+.006*j,z-d+f,z+d-f,c)
    for x in (2.,11.51):
        box(a,x,x+6.49,1.,1.335,3.38,3.58,WALNUT)
        box(a,x,x+6.49,1.34,1.42,3.32,3.64,RED)
    for x in (8.55,11.45):
        box(a,x-.09,x+.09,1.008,1.51,3.3,3.64,DARK)
        box(a,x-.093,x+.093,1.51,1.59,3.29,3.65,BRONZE)
    # A persistent vacant lectern beside Keiki.
    table(a,13.25,9.91,.68,.42)
    for xx in (12.88,13.62):
        box(a,xx-.03,xx+.03,1.86,1.894,9.65,10.11,BRONZE)
    table(a,7.,9.43,.25,.399)
    for x in (5.5,8.5):
        table(a,x,9.43,1.24,.43)
        box(a,x-.45,x+.45,1.86,1.871,9.12,9.8,PAPER)
        for i in range(6):
            for j in range(7-i%3):
                u=x-.32+.061*i
                z=9.16+.06*j
                box(a,u,u+.024,1.871,1.875,z,z+.039,INK)
        for s in [-1,1]:
            line(a,(x+.457*s,1.889,9.1),(x+.457*s,1.889,9.84),.032,INDIGO)
        box(a,x+.725,x+1.,1.86,1.91,9.38,9.71,BLACK)
        box(a,x+.755,x+.97,1.91,1.915,9.42,9.67,INK)
        for j in range(4):
            top=1.86+j*.056
            box(a,x-1.04,x-.62,top,top+.056,9.25,9.57,INDIGO)
            box(a,x-1.02,x-.64,top+.008,top+.048,9.238,9.25,PAPER)
    return a


def table(a,x,z,w,d):
    for side in (-1,1):
        u=x+side*(w-.14)
        box(a,u-.061,u+.061,1.,1.8,z-d+.05,z+d-.05,BLACKRED)
    box(a,x-w,x+w,1.725,1.86,z-d,z+d,DARK)
    box(a,x-w-.012,x+w+.012,1.772,1.783,z-d-.012,z+d+.012,BRONZE)


def tome():
    g=Mesh()
    for y in (-.087,.071):
        box(g,-.31,.31,y,y+.016,-.214,.214,BLACKRED)
    box(g,-.30,.297,-.071,.071,-.202,.202,IVORY)
    box(g,-.31,-.283,-.083,.081,-.214,.214,RED)
    for x in (-.25,.22):
        box(g,x-.019,x+.019,-.091,.092,-.22,.22,BRONZE)
    box(g,-.144,.144,.088,.094,-.117,.117,GOLD)
    box(g,-.131,.131,.094,.098,-.104,.104,BLACKRED)
    for i in range(3):
        for j in range(4):
            x=-.076+i*.063
            z=-.065+j*.041
            box(g,x,x+.035,.098,.104,z,z+.021,PAPER)
    return g


def brush():
    g=Mesh()
    for y,h,w,c in [(0,.073,.012,INK),(.072,.115,.021,PAPER),(.11,.46,.014,BRONZE),(.46,.48,.015,RED)]:
        line(g,(0,y,0),(0,h,0),w,c)
    return g


def chain():
    g=Mesh()
    for x in [-.7,.7]:
        box(g,x-.044,x+.044,0,.89,-.048,.048,BLACKRED)
        box(g,x-.052,x+.052,.86,.941,-.058,.058,GOLD)
    for i in range(16):
        u,v=i/8.-1.,(i+1)/8.-1.
        line(g,(.7*u,.56+.225*u*u,0),(.7*v,.56+.225*v*v,0),.029,BRONZE)
        if i in (2,6,10,14):box(g,.7*u,.7*u+.094,.36+.23*u*u,.57+.225*u*u,-.017,.016,IVORY)
    return g


def writing(parts):
    """Alternate short brush strokes over the page. Preserve all skirt channels."""
    names={b["name"]:b for b in parts}
    assert sum(not n.startswith("skirt") for n in names)==50
    rows=[[] for b in parts]
    for t in range(91):
        phase=t/90.
        angle=phase*6*pi
        world,targets={},{}
        for b,out in zip(parts,rows):
            name=b["name"]
            key=blend(b["keys"][2186],b["keys"][2186],0.)
            parent=world.get(b["parent"],np.eye(4))
            if name in ("spine","neck"):
                tilt=-.124 if name=="spine" else -.364+.035*cos(angle)
                basis=local_matrix(key)@parent
                basis[:3,:3]=basis[:3,:3]@matrix(np.array([0.,0.,1.]),tilt)
                key["q"]=quaternion((basis@np.linalg.inv(parent))[:3,:3])
            if name.startswith("upper"):
                at=(local_matrix(key)@parent)[3,:3]
                aim=[31.+5.*sin(angle),93.+1.7*cos(2.*angle),12.+6.*cos(phase*2*pi)+2.2*sin(3*angle)] if name=="upperF" else [30.,78.,-20.]
                hands(b,names,at,np.array(aim),targets)
            if name in targets:
                local=targets[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if out and out[-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            out.append(key)
    return rows


def carry(parts):
    """Keep the gilded binding in both hands during the turn and departure."""
    rows=[[] for b in parts]
    names={b["name"]:b for b in parts}
    for frame in range(33):
        world,targets={},{}
        for b,out in zip(parts,rows):
            name=b["name"]
            sample=b["keys"][312+frame]
            key=blend(sample,sample,0.)
            parent=world.get(b["parent"],np.eye(4))
            if name.startswith("upper"):
                at=(local_matrix(key)@parent)[3,:3]
                hands(b,names,at,np.array([33.,71.,np.sign(at[2])*15.2]),targets)
            if name in targets:
                local=targets[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if out and out[-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            out.append(key)
    return rows


def art():
    root=PROJECT/"resource/native_environment"
    for name,g in [("hall",hall()),("book",tome()),("brush",brush()),("cord",chain())]:
        save(root,"scribe_"+name,g)
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    write(root/"scribe_ink.mot",motion_bytes(parts,writing(parts)))
    write(root/"scribe_carry.mot",motion_bytes(parts,carry(parts)))
    objects=[["stacks_bay"+str(i),x,1.,12.8,1.,0.] for i,x in enumerate([4.,6.,8.,12.,16.])]
    for x,z in ((3.1,4.2),(16.9,4.2),(3.,11.),(17.,11.),(8.68,3.66),(11.32,3.66)):
        objects.append(["hoshi_andon",x,1.,z,.88,0.])
    row=dict(terrain="scribe_hall",hideStockScenery=True,placements=objects)
    write(root/"rows/M338.json",(json.dumps(row,indent=2)+"\n").encode())


def floor():
    import playbot
    name="tmp/scribe_"+uuid.uuid4().hex+".bw"
    steps=["wait 1600","evalf "+str(Path(__file__).resolve().with_name("scriptorium_floor.sk")),"wait 640"]
    _,late=playbot._launch("scribe_floor","M296",12,15,steps,vars_="G673",lead="P104",lv="41",
                           quiet=True,hidden=True,extra=["scribefloor "+name],secs=65)
    f=Path(playbot.TOOL)/name
    if late or not f.exists():raise RuntimeError("Check scribe_floor")
    write(PROJECT/"data/mapdata/M338.bw",f.read_bytes())
    f.unlink()


if __name__=="__main__":
    art()
    if "--floor" in sys.argv:floor()
