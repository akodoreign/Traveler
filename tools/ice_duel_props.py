"""A shallow shelf of lake ice, pennants, practice swords and the treaty bow."""
from math import cos, sin, pi
from random import Random
from borders.mesh import Mesh
from court_frames import save, PROJECT, BRONZE, GOLD, CREAM, RED
from stacks_props import line, box, CEDAR, WALNUT
from dojo_props import BLUE, INDIGO, PAPER, LACE, ASH

COLD=(64,130,161)
CLEAR=(112,178,205)
RIME=(189,225,245)
FOAM=(252,249,236)
TEAL=(27,110,125)


def triangle(m,a,b,c,colors):
    # Separate normals on the reverse. Sharing points would cancel both.
    for face in [(0,1,2),(0,2,1)]:
        m.tris("ink",[a,b,c],[face],[(0,0),(1,0),(0,1)],colors)


def shelf():
    m=Mesh()
    rng=Random(228)
    # Shore is at local +1.44. All water outside this small cove and the
    # memorial lantern drift to its west stay open.
    outline=[(-1.94,.37),(-1.82,-.39),(-1.53,-.79),(-.79,-1.),(-.28,-.91),
             (.22,-1.01),(1.33,-.96),(1.71,-.68),(1.89,.16),(1.76,.94),
             (1.44,1.41),(.46,1.44),(-.66,1.44),(-1.51,1.4),(-1.89,.89)]
    ring=[(x,0.,z)for x,z in outline]
    ridge=[(x*.71,-.001,z*.68) for x,z in outline]
    center=(.081,.001,.32)
    for i,a in enumerate(ring):
        b=ring[i-1]
        p,q=ridge[i],ridge[i-1]
        ac=(a[0]*.982,-.169,a[2]*.976)
        bc=(b[0]*.982,-.169,b[2]*.976)
        triangle(m,ac,a,b,[COLD,RIME,RIME])
        triangle(m,bc,ac,b,[COLD,COLD,RIME])
        triangle(m,a,b,p,[RIME,FOAM if i%4==2 else RIME,CLEAR])
        triangle(m,b,q,p,[RIME,CLEAR,CLEAR])
        triangle(m,q,p,center,[CLEAR,(155,202+i,226),(162,203,226)])
        for j in range(4):
            s=rng.random()
            x,z=a[0]*s+b[0]*(1.-s),a[2]*s+b[2]*(1.-s)
            y=.004+.002*j
            triangle(m,(x,y,z),(x*.87,y,z*.88),(x*.94+.052,y,z*.88+.034),[PAPER,RIME,CLEAR])
    # Hairline crystalline seams below the frost at the outside edges.
    for i in (0,1,3,6,8):
        x,y,z=ring[i]
        for j in range(5):
            end=(x*.94+rng.uniform(-.06,.06),.01,z*.917+rng.uniform(-.04,.05))
            line(m,(x,.01,z),end,.006 if j<3 else .003,FOAM)
            if j==1:line(m,(x,.01,z),(x*.93,.01,z+.116),.004,FOAM)
            x,y,z=end
    for d in (-1,1):
        for i in range(16):
            def arc(j):
                return d*(.85+.38*cos(j*pi/18-.93)),.009,.37*sin(j*pi/18-.93)
            line(m,arc(i),arc(i+1),.008,RIME)
    for i in range(42):
        x,z=rng.uniform(-1.4,1.45),rng.uniform(-.82,1.07)
        line(m,(x,.007,z),(x+.093,.007,z+.027),.0035,RIME)
    return m


def mark():
    m=Mesh()
    for b,h,c in ((.125,.055,INDIGO),(.109,.082,BRONZE),(.087,.108,CEDAR)):
        box(m,-b,b,0.,h,-b,b,c)
    line(m,(0,.076,0),(0,.621,0),.017,WALNUT)
    line(m,(-.022,.584,0),(.211,.584,0),.012,BRONZE)
    triangle(m,(.009,.58,0),(.209,.58,0),(.022,.425,-.011),[RED,LACE,RED])
    line(m,(.038,.519,-.007),(.102,.555,-.007),.012,CREAM)
    return m


def shinai(c):
    m=Mesh()
    line(m,(-.138,0,0),(.107,0,0),.022,WALNUT)
    for i in range(9):
        x=-.132+i*.027
        line(m,(x,0,0),(x+.016,0,0),.023,c)
    line(m,(.081,0,0),(.103,0,0),.046,BRONZE)
    for j in range(13):
        def point(i):
            return .101+i*.043,.021*(i/13)**2,0.
        line(m,point(j),point(j+1),.021,ASH if j<11 else c)
    line(m,(.662,.021,0),(.67,.021,0),.022,CREAM)
    return m


def yumi():
    m=Mesh()
    def tip(i):
        t=i/17.
        return .143*t*t+.02*sin(t*pi),t*.743+.126,0.
    for i in range(-17,17):
        line(m,tip(i),tip(i+1),.017 if abs(i)<8 else .012,WALNUT)
        for k in range(3):
            a=i+k/3.
            line(m,tip(a),tip(a+.245),.018 if abs(i)<8 else .013,
                 INDIGO if -6<i<0 else LACE if abs(i)==13 else GOLD if i%3==0 else ASH)
    line(m,tip(-17),tip(17),.003,CREAM)
    return m


def grips():
    """Two wrists around one hilt. Keep feet planted through a high and a low parry."""
    from drop_soup_motion import local_matrix,matrix,quaternion,smooth
    from quarry_motion import blend
    from motfile import load
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    import numpy as np
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for end in ((25.,88.,.99,-.15),(26.,51.,-.66,-.29),(34.,70.,.03,-.27),(16.,57.,-.99,-.11)):
        for frame in range(32):
            u=smooth(frame,0,30)
            x,y,angle,pitch=np.array((23.,68.,.27,-.1))*(1-u)+np.array(end)*u
            world,goals={},{}
            for i,b in enumerate(parts):
                n=b["name"]
                parent=world.get(b["parent"],np.eye(4))
                base=b["keys"][2186]
                key=blend(base,base,0.)
                tilt={"spine":pitch,"head":-.29*pitch}.get(n)
                if tilt:
                    w=(local_matrix(key)@parent)[:3,:3]
                    basis=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                    key["q"]=quaternion(basis/np.array(key["s"])[:,None])
                if n.startswith("upper"):
                    shoulder=(local_matrix(key)@parent)[3,:3]
                    sign=np.sign(shoulder[2])
                    target=np.array([x+sign*4.65*cos(angle),y+sign*4.65*sin(angle),sign*2.6])
                    hands(b,named,shoulder,target,goals)
                if n in goals:
                    local=goals[n]@np.linalg.inv(parent)
                    key["q"]=quaternion(local[:3,:3])
                if rows[i] and rows[i][-1]["q"]@key["q"]<0.:key["q"]=-key["q"]
                world[b["id"]]=local_matrix(key)@parent
                rows[i].append(key)
    return motion_bytes(parts,rows)


def art():
    from hoshi_roofs import write
    dest=PROJECT/"resource/native_environment"
    write(dest/"ice_duel_grip.mot",grips())
    for k,obj in (("shelf",shelf()),("west",shinai(BLUE)),("east",shinai(RED)),("mark",mark()),("bow",yumi())):
        save(dest,"ice_duel_"+k,obj)


if __name__=="__main__":
    art()
