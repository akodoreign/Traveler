"""Walking from the clearing to the root, then taking the weight off both knees."""
from math import sqrt,cos,sin,pi,atan2
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from court_frames import PROJECT
from drop_soup_motion import aim,unit,matrix,quaternion,smooth,local_matrix
from foe_fidgets import motion_bytes
from human_fit import read
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands

GRADE=(1.99392,1.99061,1.98936,1.99315,1.99962,2.01021,2.02018,2.03004,2.03940,2.04688,2.052)
HEIGHT=.01125*1.1483
FORWARD=.01125*.99*1.075
WIDTH=.01125*1.025*1.075

def legs(b,named,hip,ankle,out,side,low):
    foot=named["foot"+b["name"][-1]]
    shin=named["shin"+b["name"][-1]]
    a=np.linalg.norm(shin["bind"][3,:3]-b["bind"][3,:3])
    c=np.linalg.norm(foot["bind"][3,:3]-shin["bind"][3,:3])
    axis=unit(ankle-hip)
    length=np.clip(np.linalg.norm(ankle-hip),abs(a-c)+.02,a+c-.022)
    flat=(a*a+length*length-c*c)/(2*length)
    guide=np.array([1.-.78*low,.925*low,side*(.118+.037*low)])
    angle=unit(guide-axis*(guide@axis))
    knee=hip+axis*flat+angle*sqrt(a*a-flat*flat)
    out[b["name"]]=aim(b,shin,hip,knee)
    out[shin["name"]]=aim(shin,foot,knee,hip+axis*length)
    out[foot["name"]]=foot["bind"]
    return knee

def land(parts,u,yseat=22.285,reach=9.81,phase=.0):
    named={p['name']:p for p in parts}
    keys=[]
    world={}
    goals={}
    settled=smooth(u,0.,1.)
    pivot=smooth(u,.18,1.)
    cenX=40.92*(1.-pivot)+reach*pivot
    cenY=58.65+(yseat-58.65)*settled
    bow=.469*sin(pi*settled)+.12*settled
    for i,b in enumerate(parts):
        key=blend(b["keys"][2186],b["keys"][2186],0.)
        parent=world.get(b['parent'],np.eye(4))
        name=b["name"]
        side=1. if name.endswith("F") else -1.
        if name in ("pelvis","sheathed"):
            key["p"][:]=[cenX-40.92,cenY,0.]
        if name in ("spine","head"):
            basis=(local_matrix(key)@parent)[:3,:3]
            basis=basis@matrix(np.array([0.,0.,1.]),-bow*(1. if name=="spine"else -.27))
            if name=="head":
                # Lift her eyes to Sayo before she smiles.
                basis=basis@matrix(np.array([0.,1.,0.]),.084*settled)
                basis=basis@matrix(np.array([0.,0.,1.]),.147*settled-.152*sin(phase*pi))
            key["q"]=quaternion((basis@np.linalg.inv(parent[:3,:3]))/np.array(key["s"])[:,None])
        if name.startswith(("thigh","upper")):
            anchor=(local_matrix(key)@parent)[3,:3]
            if name.startswith("thigh"):
                legs(b,named,anchor,np.array([0.,5.87+.13*side,13.59*side]),goals,side,settled)
            else:
                target=np.array([cenX-40.92+6.+11.*settled+13.*sin(settled*pi),cenY+2.+11.*settled,side*(15.+3.*settled)])
                hands(b,named,anchor,target,goals)
        if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
        if name.startswith(("skirt0a","skirt1a","skirt7a")):
            basis=(local_matrix(key)@parent)[:3,:3]
            basis=basis@matrix(np.array([0.,0.,1.]),1.553*settled)
            key["q"]=quaternion((basis@np.linalg.inv(parent[:3,:3]))/np.array(key["s"])[:,None])
        world[b['id']]=local_matrix(key)@parent
        keys.append(key)
    return keys



# Ten strides then a turn on three short alternating contacts. The two
# final sole positions are also used for the whole seated sequence.
def plantPath(s):
    return .5*s*s if s<1. else s-.5 if s<10. else 10.-.5*max(0.,11.-s)**2

def path(s,foot=False):
    travel=min(10.,s) if foot else plantPath(s)
    v=travel*.1
    w=int(min(9,travel))
    y=GRADE[w]+(GRADE[w+1]-GRADE[w])*(10.*v-w)
    a=atan2(3.48,2.536)
    heading=a+(pi-a)*smooth(s,10.1,12.89)
    return np.array([21.12+3.48*v,y,7.864+2.536*v]),heading

def axes(a):
    return np.array([sin(a),0.,cos(a)]),np.array([-cos(a),0.,sin(a)])

# The two sides of this path sit on opposite sides of the central grade.
# Corrections in metres at each measured shoe contact, through the turn.
LEVELS=(.00265,-.0036,.00365,-.00225,.00499,-.00104,.00546,-.00102,.00419,-.00139,.00339,0.,0.,0.)

def step(s,side):
    a=1 if side>0 else 2
    last=max(0,2*int((s+2-a)//2)+a-2)
    next=a if not last else last+2
    def plant(n):
        stance,h=path(n,True)
        front,flank=axes(h if n<12 else pi)
        gap=.077 if not n else .105 if n<12 else 13.59*WIDTH
        landY=-.00283 if not n and side>0 else LEVELS[n]
        return stance+flank*gap*side+np.array([0.,HEIGHT*(5.87+.13*side)+landY,0.]),h if n<12 else pi
    one,turn=plant(last)
    if s<=next-1 or next>13:return one,turn
    two,target=plant(next)
    u=s-next+1.
    amount=smooth(u,0.,1.)
    return one+(two-one)*amount+np.array([0.,.078*sin(pi*u)**2,0.]),turn+(target-turn)*amount

def cross(parts,s):
    if s>=13.:return land(parts,0.)
    root,h=path(s)
    front,flank=axes(h)
    named={b["name"]:b for b in parts}
    world={};goals={};keys=[]
    weight=1.-smooth(s,9.,13.)
    lift=sin(pi*s)**2
    lean=(58.27-2.375*(1.-lift))*weight+58.65*(1.-weight)
    for b in parts:
        key=blend(b["keys"][2186],b["keys"][2186],0.)
        parent=world.get(b["parent"],np.eye(4))
        name=b["name"]
        side=1. if name.endswith("F")else -1.
        if name in ("pelvis","sheathed"):
            key["p"][:]=[0.,lean,-1.2*sin(pi*s)*weight]
        if name in ("spine","head"):
            basis=(local_matrix(key)@parent)[:3,:3]
            basis=basis@matrix(np.array([0.,1.,0.]),.118*cos(pi*s)*weight if name=="spine" else -.184*sin(s*.75)*weight)
            key["q"]=quaternion((basis@np.linalg.inv(parent[:3,:3]))/np.array(key["s"])[:,None])
        if name.startswith(("thigh","upper")):
            hip=(local_matrix(key)@parent)[3,:3]
            if name.startswith("thigh"):
                goal,turn=step(s,side)
                delta=goal-root
                ankle=np.array([delta@front/FORWARD,delta[1]/HEIGHT,delta@flank/WIDTH])
                legs(b,named,hip,ankle,goals,side,0.)
                goals["foot"+name[-1]]=goals["foot"+name[-1]].copy()
                goals["foot"+name[-1]][:3,:3]=goals["foot"+name[-1]][:3,:3]@matrix(np.array([0.,1.,0.]),turn-h)
            else:
                hands(b,named,hip,np.array([6.+12.*side*cos(pi*s)*weight,lean+2.+3.*lift*weight,side*15.]),goals)
        if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
        keys.append(key)
        world[b["id"]]=local_matrix(key)@parent
    return keys

def answer(parts,t,sayo):
    named={b["name"]:b for b in parts}
    out={};keys=[];world={}
    arc=smooth(t,0.,.331)*(1.-smooth(t,.63,1.)) if sayo else 0.
    for b in parts:
        key=blend(b["keys"][2186],b["keys"][2186],0.)
        parent=world.get(b["parent"],np.eye(4))
        name=b["name"]
        if name in ("head","spine"):
            basis=(local_matrix(key)@parent)[:3,:3]
            nod=.041*sin(2*pi*t)+.102*arc*sin(pi*t*4.)
            basis=basis@matrix(np.array([0.,0.,1.]),nod*(.76 if name=="head"else .24))
            basis=basis@matrix(np.array([0.,1.,0.]),.081*sin(2*pi*t))
            key["q"]=quaternion((basis@np.linalg.inv(parent[:3,:3]))/np.array(key["s"])[:,None])
        if name.startswith("upper"):
            side=1. if name.endswith("F")else -1.
            hand=np.array([5.+12.*arc,62.+24.*arc,side*(15.+8.*arc)])
            hands(b,named,(local_matrix(key)@parent)[3,:3],hand,out)
        if name in out:key["q"]=quaternion((out[name]@np.linalg.inv(parent))[:3,:3])
        keys.append(key)
        world[b["id"]]=local_matrix(key)@parent
    return keys

def motion():
    with TemporaryDirectory()as folder:
        path=Path(folder)/'town.mot'
        path.write_bytes(read('resource/native_chara/town.mot'))
        parts=load(path)["parts"]
    tracks=[[]for _ in parts]
    for frame in range(337):
        if frame<131:pose=cross(parts,frame*.1)
        elif frame<201:pose=land(parts,(frame-130)/70.)
        elif frame<236:pose=land(parts,1.,phase=(frame-200)/35.)
        elif frame<287:pose=answer(parts,(frame-236)/50.,True)
        else:pose=answer(parts,(frame-287)/49.,False)
        for row,key in zip(tracks,pose):
            if row and row[-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            row.append(key)
    return motion_bytes(parts,tracks)

def build(base):
    (base/'court_jade_root.mot').write_bytes(motion())

if __name__=="__main__":build(PROJECT/'resource/native_environment')
