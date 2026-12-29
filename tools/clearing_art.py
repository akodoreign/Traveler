"""Two lacquered saya, a folded letter and knotted ropes for the cedar."""
from math import sin, cos, pi
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import line
from payroll_props import box, plane, precise

TAU = 2.*pi
ROPE = (195, 142, 83)
DARK = (94, 55, 32)
RED = (175, 45, 34)
IVORY = (250, 239, 207)
BLUE = (55, 79, 119)
BLACK = (23, 26, 39)
METAL = (202, 158, 86)


def path(g, points, r, color):
    for p,q in zip(points, points[1:]):
        line(g, p, q, r, color)


# Cross-sections of the posed L_ronin robe at heights 53, 55.35, 57.7.
# Distances to its supporting planes every 15 degrees, starting at the front.
# Each waist is scaled to that actor's own native skeleton in the scene.
WAIST = (
    (9.2,10.1,11.5,12.1,12.3,12.5,12.,12.,11.8,11.2,11.,10.4,
     9.9,10.5,11.4,11.8,11.8,11.7,12.1,12.9,12.9,12.1,10.7,9.8),
    (8.7,9.5,10.8,11.6,11.9,12.2,11.9,11.9,11.8,11.5,11.2,10.7,
     10.1,10.7,11.6,11.8,11.8,11.7,11.9,12.5,12.5,11.7,10.3,9.3),
    (8.3,9.1,10.4,11.3,11.7,12.,11.8,11.7,11.7,11.6,11.2,10.8,
     10.2,10.6,11.5,11.8,11.8,11.6,11.8,12.1,12.,11.3,10.1,9.),
)


def cords():
    g = Mesh()
    for j,planes in enumerate(WAIST):
        points=[]
        for i in range(65):
            t=i*TAU/64.
            r=min((d+.96)/max(.001,cos(t-k*TAU/24.)) for k,d in enumerate(planes))
            points.append((-.01*r*sin(t),.0235*j+.002*sin(3.*t+j),.01*r*cos(t)))
        path(g,points,.01135,DARK)
        path(g,[(x,y+.005,z) for x,y,z in points],.0087,ROPE)
    # The fixed knot faces the cedar. Both lines enter it directly.
    path(g,[(-.061,.015,-.104),(.022,.041,-.116),(.032,.007,-.114),
            (-.028,.045,-.114),(.057,.021,-.108)],.011,ROPE)
    path(g,[(-.039,.034,.092),(.026,.053,.096),(.033,.003,.099),
            (-.019,.042,.102),(.013,.041,.102),(.034,-.091,.118)],.011,ROPE)
    return g


def tether():
    g=Mesh()
    for i0 in range(3):
        path(g,[(.011*sin(t),.011*cos(t),i/36.) for i in range(37)
                for t in [i*.922+TAU/3.*i0]],.009,ROPE if i0 else DARK)
    return g


def sword(wrap):
    g=Mesh()
    # Origin is the middle of the gift. The points project to the bearer's left.
    h=lambda u:.115*u*u-.008
    for i in range(16):
        a,b=-.566+.067*i,-.499+.067*i
        color=wrap if i<4 else BLACK
        line(g,(a,h(a),0.),(b,h(b),0.),.020,color)
        line(g,(a,h(a)+.016,0.),(b,h(b)+.016,0.),.004,METAL if i<4 else (68,78,94))
    for i in range(10):
        x=-.559+i*.024
        for z in [-.019,.019]:
            line(g,(x,h(x)-.013,z),(x+.021,h(x)+.013,z),.004,(135,118,87))
    box(g,-.297,h(-.297),0.,.023,.113,.089,METAL)
    box(g,-.296,h(-.297),0.,.032,.085,.065,BLACK)
    for x in [-.567,-.273,-.197,.496]:
        box(g,x,h(x),0.,.019,.047,.045,METAL)
    path(g,[(-.23,.016,0.),(-.164,-.094,.012),(-.154,-.042,.027),(-.214,-.068,.04)],.007,wrap)
    return g


def pile():
    g=Mesh()
    for n,tint in enumerate((BLUE,(40,54,88),BLUE,(80,107,153))):
        x=.047*sin(3.1+n*1.91)
        w=.599-.053*n
        z=.043*sin(2.+n)
        box(g,x,.025+n*.052,z,w,.05,.357,tint)
        box(g,x+.056,.037+n*.052,z-.172,.076,.02,.023,IVORY)
        path(g,[(x-w*.5,.01+n*.052,z-.181),(x,.019+n*.052,z-.197),
                (x+w*.5,.017+n*.052,z-.181)],.008,(122,154,184))
    for i in range(6):
        x=.209+i*.054
        line(g,(x,.036,.058),(x+.037,.022,.378),.024,(31,44,77))
    return g


def letter(opened=False):
    g=Mesh()
    if not opened:
        box(g,0.,0.,0.,.273,.014,.16,IVORY)
        path(g,[(-.13,.01,.071),(0.,.012,-.02),(.13,.01,.071)],.0038,(182,157,113))
        box(g,0.,.01,.0,.025,.013,.16,RED)
        box(g,0.,.017,-.018,.05,.014,.05,RED)
        line(g,(-.01,.03,.001),(.015,.03,-.023),.004,METAL)
        return g
    # Read surface faces slightly up and toward the reader.
    def pt(x,y):
        return (x,y*.64,.71*y+.23*abs(x))
    for a,b in [(-.198,0.),(.0,.198)]:
        plane(g,[pt(a,-.113),pt(b,-.113),pt(b,.113),pt(a,.113)],IVORY)
    for j in range(13):
        x=.175-.028*j
        for i in range(7+(j%4)):
            y=.087-.018*i
            a,b,z=pt(x,y)
            line(g,(a-.004,b+.003,z-.006),(a+.008,b+.001,z-.012),.0024,BLACK)
    box(g,-.16,-.038,-.015,.039,.03,.025,RED)
    return g


FORMS=dict(jacket=pile, sash=cords, line=tether, black=lambda:sword(BLUE),
           white=lambda:sword(IVORY), missive=letter, open=lambda:letter(True))


def poses():
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from foe_fidgets import motion_bytes
    from motfile import load
    from quarry_motion import blend
    from ushimo_motion import hands
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for frame in range(260):
        # Drawn back against the cedar, wrists behind.
        if frame < 60:
            bend=.032
            turn=-.4*smooth(frame,0,48)
            reach=-13.
            height=65.
            width=8.
        elif frame < 140:
            # Seigen stoops, retrieves the letter and opens it.
            up=smooth(frame,86,132)
            bend=.12+.98*smooth(frame,60,85)*(1.-up)
            turn=.021
            reach=30.+4.*up
            height=68.-45.*sin(pi*smooth(frame,61,116))+15.*up
            width=7.+7.*up
        elif frame < 210:
            # Undo a knot. Pass a sheathed sword across both palms.
            grip=smooth(frame,145,178)
            bend=.085+.267*grip
            turn=0.
            reach=13.+23.*grip
            height=64.+9.*grip
            width=17.-12.*grip*(1.-smooth(frame,175,203))
        else:
            bend=.033
            turn=.494*smooth(frame,214,247)
            reach=11.
            height=65.
            width=17.
        world={}
        goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            k=blend(b["keys"][2186],b["keys"][2186],0.)
            if name in ("head","spine"):
                angle=-bend if name=="spine"else bend*.38
                rotation=matrix(np.array([0.,0.,1.]),angle)
                if name=="head":rotation=rotation@matrix(np.array([0.,1.,0.]),turn)
                rot=(local_matrix(k)@p)[:3,:3]@rotation
                k["q"]=quaternion((rot@np.linalg.inv(p[:3,:3]))/np.array(k["s"])[:,None])
            if name.startswith("upper"):
                lateral=width*(1 if name.endswith("F")else -1)
                hands(b,named,(local_matrix(k)@p)[3,:3],np.array([reach,height,lateral]),goals)
            if name in goals:k["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            world[b["id"]]=local_matrix(k)@p
            rows[j].append(k)
    # Carry the remaining blade on both hands while crossing to Yasurugi.
    # Use the town stride below the waist, easing into the presenting pose.
    walk={b["name"]:b for b in load(PROJECT/"resource/native_chara/motion_short.mot")["parts"]}
    indices={b["name"]:j for j,b in enumerate(parts)}
    hips=rows[indices["pelvis"]]
    level=local_matrix(rows[indices["spine"]][201])@local_matrix(hips[201])
    for i in range(64):
        weight=smooth(i,0,8)*(1.-smooth(i,55,63))
        for j,b in enumerate(parts):
            name=b["name"]
            still=rows[j][201]
            if name.startswith(("pelvis","thigh","shin","foot","skirt")):
                track=walk[name]
                pose=blend(still,track["keys"][64+i-track["start"]],weight)
            elif name=="spine":
                loc=level@np.linalg.inv(local_matrix(hips[-1]))
                pose=dict(still,q=quaternion(loc[:3,:3]/np.array(still["s"])[:,None]))
            else:
                pose=dict(still)
            if rows[j][-1]["q"]@pose["q"]<0:pose["q"]=-pose["q"]
            rows[j].append(pose)
    return motion_bytes(parts,rows)


def build(root):
    from hoshi_roofs import write
    for key,make in FORMS.items():
        save(root,"clearing_"+key,precise(make()))
    write(root/"clearing_cedar.mot", poses())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
