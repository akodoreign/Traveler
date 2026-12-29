"""The practice court, two folded messages and the Crab's spare kabuto."""
from math import cos, sin, pi
from borders.mesh import Mesh
from court_frames import save, PROJECT, BRONZE, GOLD, CREAM, RED, BLACK
from stacks_props import line, box, CEDAR, WALNUT

BLUE=(32,64,111)
INDIGO=(21,32,60)
PAPER=(252,244,219)
LACE=(116,36,27)
ASH=(192,140,82)


def letter(c, sign):
    m=Mesh()
    box(m,-.158,.158,-.009,.008,-.095,.095,CREAM)
    box(m,-.155,.155,.008,.016,-.091,.092,PAPER)
    box(m,-.157,.157,.016,.023,-.092,.015,PAPER)
    for x in (-.116,.116):
        box(m,x-.009,x+.009,-.012,.027,-.097,.097,c)
    for i in range(5):
        x=.073-.019*i
        for j in range(3):
            z=.032+j*.015
            line(m,(x,.017,z),(x+sign*.005,.017,z+.01),.002,BLACK)
    m.tube("ink",(0.,.022,.001),(0.,.037,.001),.029,9,col=c)
    for d in (-1,1):
        line(m,(0.,.037,.001),(.01*d,.037,.012),.003,GOLD)
    return m


def kabuto():
    m=Mesh()
    # Riveted navy bowl, stepped neck lames and gilt kuwagata.
    for i in range(9):
        r=.154*cos(i*pi/18)
        y=.076+.134*sin(i*pi/18)
        m.tube("ink",(0,y,0),(0,.076+.134*sin((i+1)*pi/18),0),r,24,col=BLUE if i==0 else INDIGO)
    for i in range(0,24,2):
        a=i*pi/12
        def cap(j):
            r=.157*cos(j*pi/18)
            return r*cos(a),.08+.134*sin(j*pi/18),r*sin(a)
        for j in range(9):
            line(m,cap(j),cap(j+1),.004,BRONZE)
    for j in range(3):
        r=.167+j*.014
        y=.053-.031*j
        for i in range(21):
            # Mirrored around the crest, with the opening at the front.
            for d in (-1,1):
                def point(k,h):
                    a=k*.118
                    return d*r*sin(a),h,r*cos(a)
                p=[point(i,y),point(i+1,y),point(i+1,y+.034),point(i,y+.034)]
                m.tris("ink",p,[(0,1,2),(0,2,3),(2,1,0),(3,2,0)],[(0,0),(1,0),(1,1),(0,1)],[BLUE]*4)
                line(m,p[0],p[1],.004,LACE)
                if i%3==0:line(m,p[0],p[3],.004,BRONZE)
    box(m,-.128,.128,.079,.091,-.188,-.095,INDIGO)
    line(m,(-.128,.083,-.188),(.128,.083,-.188),.005,BRONZE)
    for d in (-1,1):
        line(m,(0,.1,-.164),(.082*d,.15,-.17),.019,GOLD)
        line(m,(.082*d,.15,-.17),(.161*d,.258,-.112),.014,GOLD)
        line(m,(.161*d,.258,-.112),(.176*d,.304,-.105),.008,GOLD)
    m.tube("ink",(0,.118,-.159),(0,.118,-.188),.03,12,col=BRONZE)
    return m


def rack():
    m=Mesh()
    for x in (-.353,.353):
        box(m,x-.047,x+.047,0.,.054,-.157,.157,WALNUT)
        box(m,x-.028,x+.028,.044,.674,-.018,.018,CEDAR)
        for h in (.296,.52):
            box(m,x-.019,x+.019,h-.033,h,-.125,0.,WALNUT)
            box(m,x-.019,x+.019,h,h+.042,-.123,-.103,CEDAR)
        box(m,x-.036,x+.036,.65,.681,-.028,.026,BRONZE)
    box(m,-.43,.43,.104,.177,-.036,.034,WALNUT)
    # A pair of practice swords facing opposite ends of the same rack.
    for d,h in ((-1,.323),(1,.547)):
        for i in range(14):
            def blade(k):
                u=k/14
                return .745*u-.256,h+.042*u*u,-.069
            a,b=blade(i),blade(i+1)
            line(m,(a[0]*d,*a[1:]),(b[0]*d,*b[1:]),.021,ASH)
        line(m,(-.522*d,h,-.069),(-.251*d,h,-.069),.023,WALNUT)
        for j in range(7):
            x=(-.51+j*.031)*d
            line(m,(x,h,-.069),(x+.012*d,h,-.069),.024,BLUE if d==1 else RED)
        line(m,(-.284*d,h,-.069),(-.264*d,h,-.069),.051,BRONZE)
    return m


def offer_motion():
    """Two-handed transfer across the difference in height between the three adults."""
    from drop_soup_motion import local_matrix,matrix,quaternion,smooth
    from quarry_motion import blend
    from motfile import load
    from ushimo_motion import hands
    from foe_fidgets import motion_bytes
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    import numpy as np
    # Adult roles use different field scales and shoulder heights. The
    # carrier reaches up as each armoured partner lowers his wrists.
    near=(7.,62.,14.,-.08)
    crab=(30.,68.,8.9,-.427)
    shiba=(29.,63.3,8.6,-.52)
    for start,end in (((15.,67.,9.,-.11),crab),
                      (near,(31.4,81.5,9.,-.14)),
                      ((15.,67.,9.,-.11),shiba),
                      (shiba,(19.,79.5,10.7,-.06)),
                      (near,(20.,55.,12.,-.58))):
        for t in range(40):
            u=smooth(t,1,36)
            x,y,spread,pitch=np.array(start)+(np.array(end)-start)*u
            world,goals={},{}
            for i,b in enumerate(parts):
                n=b["name"]
                parent=world.get(b["parent"],np.eye(4))
                base=b["keys"][2186]
                key=blend(base,base,0.)
                tilt={"spine":pitch,"head":-.177-.36*pitch}.get(n)
                if tilt:
                    w=(local_matrix(key)@parent)[:3,:3]
                    basis=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                    key["q"]=quaternion(basis/np.array(key["s"])[:,None])
                if n.startswith("upper"):
                    shoulder=(local_matrix(key)@parent)[3,:3]
                    target=np.array([x,y,np.sign(shoulder[2])*spread])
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
    write(dest/"dojo_offer.mot",offer_motion())
    for tag,mesh in (("crab",letter(BLUE,1)),("shiba",letter(RED,-1)),("kabuto",kabuto()),("rack",rack())):
        save(dest,"dojo_"+tag,mesh)


if __name__=="__main__":
    art()
