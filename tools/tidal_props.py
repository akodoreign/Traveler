"""Crane letter of introduction and a two-person gesture using the travel rig."""
from math import pi, sin, cos
from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import line
from payroll_props import box, precise
from archive_props import PAPER, ROLLED, INK, WAX, GOLD, BROWN, RED


def letter():
    g=Mesh()
    box(g,0,0,0,.189,.011,.297,PAPER)
    box(g,0,0,0,.186,.015,.294,ROLLED)
    for j in (-1,1):
        box(g,0,.008,j*.133,.185,.002,.004,RED)
        box(g,0,.008,j*.124,.185,.002,.002,GOLD)
        box(g,0,.009,j*.036,.192,.003,.006,BROWN)
    line(g,(-.068,.008,-.121),(.045,.008,.002),.002,BROWN)
    line(g,(-.068,.008,.121),(.045,.008,.002),.002,BROWN)
    for j in range(14):
        a,b=j*pi/7.,(j+1)*pi/7.
        line(g,(.029+.014*cos(a),.010,.014*sin(a)),(.029+.014*cos(b),.010,.014*sin(b)),.008,WAX)
    box(g,.029,.010,0,.017,.006,.017,RED)
    line(g,(.019,.014,-.009),(.039,.014,.009),.003,GOLD)
    return g


def passing(evening=False):
    """24mm of vertical clearance at the exchange. The receiving wrists
    come up inside the sender's outward grip."""
    import numpy as np
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from quarry_motion import blend
    from motfile import load
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes

    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for t in range(221):
        # First take, Rensei offers the letter. Second take, the escort
        # draws it close. Both stop with their feet on the same ground.
        giving=t<110
        f=t if giving else t-110
        hold=1.-smooth(f,59,95) if giving else smooth(f,12,48)
        send=smooth(f,0,42)-smooth(f,51,94)
        relax=smooth(f,94,109)
        bend=-.035-.177*send-.07*hold
        x=12.+16.*hold+13.*send
        y=67.+25.*hold+6.*send
        if giving:y+=2.4*send
        spread=15.-6.7*hold+(3.7 if giving else -1.85)*send
        if evening:
            y=64.+16.*hold+.7*send+(2.4*send if giving else 0.)
            spread=15.-8.*hold+(1.95 if giving else -1.53)*send
            bend=-.035-.119*send-.062*hold
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            tilt={"spine":bend,"head":-.19*hold-.045*send+.09*relax}.get(n)
            if tilt:
                mat=(local_matrix(key)@parent)[:3,:3]
                desired=mat@matrix(np.array([0.,0.,1.]),tilt)
                relative=desired@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(relative/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                hands(b,named,shoulder,np.array([x,y,np.sign(shoulder[2])*spread]),goals)
            if n in goals:
                key["q"]=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    if evening:
        # Goro turns his shoulders through one relaxed circle before the joke.
        # Keep the two contact sections above intact for both gifts.
        for f in range(49):
            a=f*np.pi/24.
            lift=.5-.5*np.cos(a)
            for i,b in enumerate(parts):
                n=b["name"]
                base=b["keys"][2186]
                key=blend(base,base,0.)
                if n.startswith("upper"):
                    side=1. if n.endswith("N") else -1.
                    key["p"]=np.array(key["p"])+np.array([2.2*np.sin(a),3.5*lift+.31*side*np.sin(a),0.])
                    mat=local_matrix(key)[:3,:3]@matrix(np.array([0.,0.,1.]),-.18*np.sin(a))
                    key["q"]=quaternion(mat/np.array(key["s"])[:,None])
                elif n in ("head","spine"):
                    angle=(-.11 if n=="head" else .068)*lift
                    mat=local_matrix(key)[:3,:3]@matrix(np.array([0.,0.,1.]),angle)
                    key["q"]=quaternion(mat/np.array(key["s"])[:,None])
                if rows[i][-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
                rows[i].append(key)
    return motion_bytes(parts,rows)


def build(root):
    from hoshi_roofs import write
    write(root/"intertidal_letter.mot",passing())
    save(root,"intertidal_letter",precise(letter()))


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
