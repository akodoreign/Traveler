"""The cove chart and two-handed grip at the stern rail of the Crane junk."""

from math import sin, cos, pi, atan2
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from fallen_maps_props import line
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box, precise
from quarry_motion import blend
from drop_soup_motion import aim, unit


def rest_arm(b,named,shoulder,target,out):
    side=b["name"][-1]
    fore=named["fore"+side]
    wrist=named["hand"+side]
    a=np.linalg.norm(fore["bind"][3,:3]-b["bind"][3,:3])
    c=np.linalg.norm(wrist["bind"][3,:3]-fore["bind"][3,:3])
    axis=unit(target-shoulder)
    length=np.clip(np.linalg.norm(target-shoulder),abs(a-c)+.01,a+c-.01)
    along=(a*a+length*length-c*c)/(2.*length)
    # Keep the upper arms hanging beside him instead of flaring the
    # elbows. Only the bent forearms spread towards the cap.
    pole=np.array([-.92,-.53,.185*np.sign(shoulder[2])])
    pole=unit(pole-axis*(pole@axis))
    elbow=shoulder+axis*along+pole*np.sqrt(a*a-along*along)
    out[b["name"]]=aim(b,fore,shoulder,elbow)
    out[fore["name"]]=aim(fore,wrist,elbow,shoulder+axis*length)



def chart():
    g=Mesh()
    ink=(45,55,73)
    sea=(64,132,149)
    leaf=(241,220,172)
    land=(177,163,101)
    box(g,0.,0.,0.,.36,.003,.24,leaf)
    for side in (-1,1):
        box(g,.169*side,.0025,0.,.0014,.0015,.222,ink)
        box(g,0.,.0025,.110*side,.338,.0015,.0014,ink)
        box(g,.178*side,.002,0.,.009,.009,.244,(136,85,44))
    def brush(points,tone,size=.0017,h=.0041):
        for a,b in zip(points,points[1:]):
            line(g,(a[0],h,a[1]),(b[0],h,b[1]),size,tone)
    brush([(-.156,-.085),(-.128,-.062),(-.103,-.070),(-.082,-.05),(-.112,-.024),
           (-.108,.009),(-.117,.032),(-.085,.063),(-.050,.068),(-.025,.103)],ink)
    for x,z,scale in ((.067,-.008,1.),(.117,.066,.45),(.003,.042,.3)):
        loop=[]
        for i in range(25):
            a=pi*i/12
            r=(.029+.008*sin(3*a)+.005*sin(5*a))*scale
            loop.append((x+r*cos(a),z+1.4*r*sin(a)))
        brush(loop,ink)
        for i in range(3):
            box(g,x-.012*scale+.007*i,.004,z+.012*scale,.004,.002,.007,land)
    for i in range(9):
        x=-.088+i*.014
        z=-.011+.017*sin(i*.4)
        brush([(x,z),(x+.007,z+.004*cos(i*.4))],sea,.0026)
    for x,z in ((-.018,-.071),(-.131,.071),(.062,.081),(.102,-.074)):
        brush([(x+.006*i,z+.003*sin(i*1.38)) for i in range(7)],sea,.001)
    for i in range(6):
        box(g,-.099+i*.009,.004,.091,.004,.002,.011,ink)
    return g


def cove():
    g=Mesh()
    red=(181,43,24)
    for i in range(20):
        a=i*pi/10
        b=a+pi/10
        line(g,(.049+.018*cos(a),.007,-.005+.012*sin(a)),
             (.049+.018*cos(b),.007,-.005+.012*sin(b)),.0024,red)
    box(g,.049,.007,-.005,.006,.002,.006,red)
    return g


def brace_legs(named, world, rows, reach):
    """Put ankles behind hips for rail clearance, keeping sole heights and toe angles."""
    tracks = {k["name"]: row for k, row in zip(named.values(), rows)}
    for side in "FN":
        thigh, calf, foot = [named[k + side] for k in ("thigh", "shin", "foot")]
        a, b, c = [world[k["id"]][3, :2] for k in (thigh, calf, foot)]
        end = c + np.array([(-6.55 - c[0]) * reach, 0.])
        d = end - a
        u = d / np.linalg.norm(d)
        l2 = (b - a) @ (b - a)
        s2 = (c - b) @ (c - b)
        along = (l2 - s2 + d @ d) / (2. * np.linalg.norm(d))
        knee = a + u * along + np.array([-u[1], u[0]]) * np.sqrt(max(0., l2 - along**2))
        def delta(before, after):
            return atan2(before[0]*after[1]-before[1]*after[0], before @ after)
        parent = world[thigh["parent"]][:3, :3]
        for k, th in [(thigh, delta(b-a, knee-a)), (calf, delta(c-b, end-knee)), (foot, 0.)]:
            final = world[k["id"]][:3, :3] @ matrix(np.array([0., 0., 1.]), th)
            key = tracks[k["name"]][-1]
            q = quaternion((final @ np.linalg.inv(parent)) / np.array(key["s"])[:,None])
            if q @ key["q"] < 0:
                q = -q
            key["q"] = q
            parent = final


def rail():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for frame in range(181):
        reach=smooth(frame,0,61)
        look=smooth(frame,164,172)
        lean=.04+.205*reach+.007*sin((frame-62)*.086)*reach
        head=.015-.188*reach-.043*look
        world={}
        goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2186]
            key=blend(base,base,0.)
            side=1 if name[-1]=="F" else -1
            if name in ("spine","head"):
                angle=-lean if name=="spine" else -head
                rot=(local_matrix(key)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),angle)
                if name=="head":
                    rot=rot@matrix(np.array([0.,1.,0.]),-.61*look)
                key["q"]=quaternion((rot@np.linalg.inv(p[:3,:3]))/np.array(key["s"])[:,None])
            if name.startswith(("thigh","foot","skirt")):
                if name.startswith("skirt"):
                    angle=-.096*reach*sin(int(name[-2])*pi/4.) if name.endswith('a')else 0.
                else:
                    angle=-.123*reach*side*(1 if name.startswith("thigh") else -1)
                rot=(local_matrix(key)@p)[:3,:3]@matrix(np.array([1.,0.,0.]),angle)
                key["q"]=quaternion((rot@np.linalg.inv(p[:3,:3]))/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                # The rail at the stern slopes toward the waist. Both palms
                # find it independently from the same shoulders.
                extent=smooth(frame,0 if side==1 else 7,58 if side==1 else 64)
                down=smooth(frame,39,68)
                settle=smooth(frame,85,123)
                target=[14.+1.75*extent+4.95*down,64.+5.5*extent-4.02*settle+.415*side*settle,
                        (13.5+8.2*extent)*side]
                rest_arm(b,named,(local_matrix(key)@p)[3,:3],np.array(target),goals)
            if name in goals:
                key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if name.startswith("hand"):
                slope=.115
                dst=np.array([[-side*sin(slope),-side*cos(slope),0.],
                              [cos(slope),-sin(slope),0.],[0.,0.,-side]])
                ready=blend(key,key,0.)
                ready["q"]=quaternion(dst@np.linalg.inv(p[:3,:3])/np.array(key["s"])[:,None])
                key=blend(key,ready,smooth(frame,8.,54.))
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
        brace_legs(named, world, rows, reach)
    return motion_bytes(parts,rows)


def build(root):
    for title,make in (("chart",chart),("cove",cove)):
        save(root,"commission_"+title,precise(make()))
    write(root/"commission_rail.mot",rail())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
