"""Fan dance and Shizue's case. Small likenesses, no copies of the stolen gear."""
from math import sin, cos, pi
from borders.mesh import Mesh
from court_frames import save, PROJECT, DARK, CREAM, BLACK, GREEN, GOLD, RED

JADE=(80,218,165)
PEARL=(255,247,211)
LACQUER=(103,28,31)


def fan():
    m=Mesh()
    for n in range(15):
        a=(n-7)*.152
        b=(n-6)*.152
        def xy(r,t):
            return (r*sin(t),r*cos(t),0.)
        def put(r1,r2,c):
            face=[xy(r1,a),xy(r2,a),xy(r2,b),xy(r1,b)]
            m.quad("ink",face,col=c)
            m.quad("ink",face[::-1],col=c)
        if n!=14:
            put(.113,.268,JADE if n%2==0 else (39,140,120))
            put(.268,.292,GOLD if n%2==0 else (255,208,79))
            put(.292,.314,GREEN)
        m.tube("ink",xy(.01,a),xy(.30,a),.0045,6,GOLD if n%2 else DARK)
    m.tube("ink",(0.,.014,-.016),(0.,.014,.016),.024,10,GOLD)
    return m


def box(m,x,z,y,w,d,h,c):
    m.box("ink",x-w/2,x+w/2,y,y+h,z-d/2,z+d/2,col=c,faces="nsewbt")


def case(lid):
    m=Mesh()
    if not lid:
        for x in (-.6,.6):
            for z in (-.31,.31): box(m,x,z,0.,.09,.1,.084,DARK)
        box(m,0.,0.,.069,1.48,.834,.189,LACQUER)
        box(m,0.,0.,.242,1.496,.84,.02,GOLD)
        box(m,0.,0.,.262,1.463,.815,.013,BLACK)
        box(m,0.,-.424,.147,.092,.027,.116,GOLD)
    else:
        box(m,0.,0.,.0,1.514,.85,.053,DARK)
        box(m,0.,0.,.053,1.475,.814,.02,GOLD)
        box(m,0.,0.,.073,1.42,.77,.022,RED)
        for x in (-.562,.562):
            box(m,x,0.,.095,.033,.76,.006,GOLD)
        for x,z,r,c in [(0.,0.,.208,GOLD),(0.,0.,.186,LACQUER),(0.,0.,.067,GOLD)]:
            m.tube("ink",(x,.095,z),(x,.15-r*.18,z),r,26,c)
        for i in range(8):
            x,z=.12*sin(i*pi/4),.12*cos(i*pi/4)
            m.tube("ink",(x,.104,z),(x,.16,z),.04,10,GOLD)
    return m


def gifts():
    m=Mesh()
    for i in range(4):
        box(m,0.,.128,.03*i,.35,.227,.03,JADE if i%2 else GREEN)
    for x in (-.119,.119): box(m,x,.128,.12,.015,.227,.003,GOLD)
    for i in range(9):
        box(m,.03*i-.124,.25,0.,.016,.105,.011,GREEN)
    m.tube("ink",(.105,.021,-.326),(-.058,.018,-.137),.014,7,GREEN)
    for i in range(7):
        x,z=.068*sin(i*.9)-.058,.068*cos(i*.9)-.137
        m.tube("ink",(x,.003,z),(x,.053+.009*i,z),.05,8,(255,111+i*14,157+i*11))
    m.tube("ink",(-.058,.004,-.137),(-.058,.092,-.137),.042,9,GOLD)
    return m


def trophies():
    m=Mesh()
    box(m,.0,.146,.0,.42,.295,.021,GOLD)
    m.quad("duty",[(-.19,.036,.273),(.19,.036,.273),(.19,.036,.019),(-.19,.036,.019)],
           [(0,0),(1,0),(1,1),(0,1)])
    box(m,.0,-.193,0.,.349,.231,.043,RED)
    for z in (-.088,-.298): box(m,.0,z,.043,.349,.018,.009,GOLD)
    m.tube("ink",(.183,.024,-.34),(.183,.024,-.04),.018,9,DARK)
    m.tube("ink",(.0,.043,-.193),(.0,.059,-.193),.082,14,GOLD)
    m.tube("ink",(.0,.049,-.193),(.0,.075,-.193),.059,14,LACQUER)
    return m


def thefts():
    m=Mesh()
    for i in range(3):
        box(m,.065+i*.011,.156-i*.016,i*.023,.19,.242,.023,PEARL if i%2==0 else CREAM)
    for i in range(4): box(m,.142-.028*i,.16,.069,.009,.103-i*.014,.005,BLACK)
    box(m,.078,-.192,0.,.144,.144,.06,GOLD)
    box(m,.078,-.192,.06,.132,.132,.079,LACQUER)
    m.tube("ink",(.078,.139,-.192),(.078,.189,-.192),.052,10,GOLD)
    m.tube("ink",(-.117,.045,-.31),(-.117,.045,-.126),.031,9,BLACK)
    m.tube("ink",(-.117,.045,-.133),(-.117,.045,-.114),.068,12,GOLD)
    m.tube("ink",(-.117,.045,-.114),(-.149,.045,.19),.03,7,PEARL)
    m.tube("ink",(-.149,.045,.19),(-.175,.045,.323),.021,7,PEARL)
    return m


def grips(parts):
    """Walking together, mirrored for either side of the passage.

    Sample the native walking cycle and bend the free elbows around their
    sleeves. The live scene aligns the palms after costume proportions.
    """
    import numpy as np
    from drop_soup_motion import local_matrix, matrix, quaternion
    from quarry_motion import blend
    from ushimo_motion import hands

    tracks=[[] for b in parts]
    named={b["name"]:b for b in parts}
    for captive in (False,True):
        for side in (-1.,1.):
            for i in range(33):
                world,target={},{}
                for j,b in enumerate(parts):
                    name=b["name"]
                    parent=world.get(b["parent"],np.eye(4))
                    base=b["keys"][2153+((i+(16 if captive else 0))%32)]
                    key=blend(base,base,0.)
                    if captive and name in ("spine","head"):
                        rot=(local_matrix(key)@parent)[:3,:3]
                        pitch=-.16 if name=="spine" else -.25
                        local=rot@matrix(np.array([.0,.0,1.]),pitch)@np.linalg.inv(parent[:3,:3])
                        key["q"]=quaternion(local/np.array(key["s"])[:,None])
                    if name.startswith("upper") and name[-1]==("F" if side>0 else "N"):
                        shoulder=(local_matrix(key)@parent)[3,:3]
                        reach=[13. if captive else -9.,66. if captive else 64.,22.5*side]
                        hands(b,named,shoulder,np.array(reach),target)
                    if name in target:
                        local=target[name]@np.linalg.inv(parent)
                        key["q"]=quaternion(local[:3,:3])
                    if tracks[j] and tracks[j][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
                    world[b["id"]]=local_matrix(key)@parent
                    tracks[j].append(key)
    return tracks


if __name__=="__main__":
    from foe_fidgets import motion_bytes
    from hoshi_roofs import write
    from motfile import load

    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    write(PROJECT/"resource/native_environment/winter_grip.mot",motion_bytes(parts,grips(parts)))
    for key,m in [("fan",fan()),("case",case(False)),("lid",case(True)),
                  ("gifts",gifts()),("trophies",trophies()),("thefts",thefts())]:
        save(PROJECT/"resource/native_environment","winter_"+key,m)
