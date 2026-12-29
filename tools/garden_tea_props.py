"""Cedar service tables, a tea set and pouring poses for the Garden inn."""
from math import cos, pi, sin

from borders.mesh import Mesh
from court_frames import PROJECT, save
from fallen_maps_props import disk, line
from payroll_props import box, precise

DARK = (61, 31, 18)
CEDAR = (166, 86, 42)
GOLD = (239, 176, 65)
RED = (129, 35, 19)
GLAZE = (27, 109, 107)
PORCELAIN = (249, 232, 184)
FAWN = (233, 188, 92)
INDIGO = (31, 61, 94)


def stand():
    g = Mesh()
    for s in (-1, 1):
        for t in (-1, 1):
            x, z = s*.306, t*.182
            box(g, x, .376, z, .063, .752, .067, DARK)
            box(g, x, .057, z, .076, .075, .074, CEDAR)
        box(g, 0, .636, s*.18, .645, .084, .04, RED)
        box(g, 0, .598, s*.18, .649, .012, .047, GOLD)
    box(g, 0, .706, 0, .724, .061, .46, DARK)
    for j in range(6):
        box(g, 0, .747, (j-2.5)*.081, .771, .042, .080,
            CEDAR if j in (1, 4) else (184, 98, 54))
    return g


def board():
    g = Mesh()
    box(g, 0, 0, 0, .558, .023, .315, DARK)
    box(g, 0, .012, 0, .547, .012, .307, RED)
    for s in (-1, 1):
        box(g, 0, .019, s*.151, .548, .031, .019, DARK)
        box(g, s*.267, .019, 0, .021, .031, .289, DARK)
        box(g, 0, .035, s*.151, .552, .007, .019, GOLD)
        box(g, s*.289, .017, 0, .037, .033, .121, CEDAR)
    return g


def body(g, x, y, z, shape):
    for (a, b, _), (c, d, col) in zip(shape, shape[1:]):
        coords=[(x+r*cos(i*pi/12),y+v,z+r*sin(i*pi/12))
                for v,r in ((a,b),(c,d)) for i in range(25)]
        g.tris("ink",coords,[(i,j,k) for t in range(24) for i,j,k in
               ((t,t+25,t+1),(t+1,t+25,t+26))],[(.5,.5)]*50,col)
    disk(g,x,y+c,z,d,d,col)


def cups():
    g=Mesh()
    body(g, 0, 0, 0, [(0,.036,None),(.011,.042,INDIGO),(.028,.056,GLAZE),
         (.075,.069,PORCELAIN),(.082,.069,INDIGO),(.090,.07,PORCELAIN),(.096,.07,GLAZE)])
    disk(g,0,.0966,0,.060,.060,(143,126,93))
    return g


def pot():
    g = Mesh()
    body(g,0,0,0,[(0,.062,None),(.036,.088,INDIGO),(.108,.101,GLAZE),
        (.115,.10,GOLD),(.156,.07,GLAZE),(.166,.074,INDIGO),(.18,.061,GLAZE),(.193,.013,GOLD)])
    # Spout at (-.178, .140). The bail stays in the server's hands.
    g.tube("ink",(-.071,.058,0),(-.133,.092,0),.037,14,col=GLAZE)
    g.tube("ink",(-.131,.090,0),(-.178,.140,0),.023,14,col=INDIGO)
    for side in (-1,1):
        line(g,(.0,.122,side*.093),(.0,.205,side*.076),.010,DARK)
        line(g,(.0,.202,side*.077),(.0,.219,side*.052),.011,CEDAR)
    line(g,(.0,.219,-.057),(.0,.219,.057),.016,CEDAR)
    return g


def rings():
    g=Mesh()
    for x in (-.196,.196):
        for t in range(15):
            if t==8:continue
            a,b=t*2*pi/15,(t+1)*2*pi/15
            line(g,(x+.045*sin(a),0,-.056+.045*cos(a)),(x+.045*sin(b),0,-.056+.045*cos(b)),.004,DARK)
    return g


def liquid(dark=False):
    g=Mesh()
    disk(g,0,0,0,.061,.061,(114,41,11) if dark else FAWN)
    disk(g,.018,.0008,-.029,.018,.005,PORCELAIN)
    return g


def drop():
    g=Mesh()
    line(g,(0,-.022,0),(0,.023,0),.007,FAWN)
    return g

def handling():
    from drop_soup_motion import local_matrix, matrix, quaternion, smooth
    from motfile import load
    from quarry_motion import blend
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    import numpy as np
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for t in range(225):
        tray=smooth(t,0,65)
        pour=smooth(t,66,137)
        drink=smooth(t,138,224)
        bend=(-.56+.32*tray if t<66 else -.43+.23*pour if t<138 else -.59+.34*drink)
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2186],0.)
            tilt={"spine":bend,"head":.03-.19*bend-.037*drink}.get(n)
            if tilt:
                mat=(local_matrix(key)@parent)[:3,:3]
                basis=mat@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(basis/np.array(key["s"])[:,None])
            if n.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                side=np.sign(shoulder[2])
                if t<66:
                    target=[34.-9.*tray,51.+17.*tray,side*12.]
                elif t<138:
                    target=[33.-2.*pour,63.+22.*pour,side*6.6]
                else:
                    target=[32.3-10.4*drink,53.+39.2*drink,side*4.45]
                hands(b,named,shoulder,np.array(target),goals)
            if n in goals:
                local=goals[n]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return motion_bytes(parts,rows)


def build(root):
    from hoshi_roofs import write
    for k,g in (("table",stand()),("tray",board()),("cup",cups()),("rings",rings()),
                ("pot",pot()),("light",liquid()),("strong",liquid(True)),("drop",drop())):
        save(root,"garden_tea_"+k,precise(g))
    write(root/"garden_tea_pour.mot",handling())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
