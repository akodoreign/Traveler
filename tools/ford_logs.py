"""Scorched beams and a spear lowered against the current."""
from math import sin,cos
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import box,precise,plane
from truce_sign import Z,X,BLACK,TIMBER,WOOD,GOLD,FINGERS,rig,hands,blend,wrist
from drop_soup_motion import matrix,local_matrix,quaternion,smooth
from foe_fidgets import motion_bytes

SCALE=.01125*np.array([.975,.988,1.005])
ANGLE=.362
D=np.array([-sin(ANGLE),cos(ANGLE),0.])
TIP=np.array([.682,-.518,-.178])
R=.0125


def beam():
    g=Mesh()
    box(g,0.,0.,0.,1.25,.164,.175,(84,52,41))
    for i in (-1.,1.):
        box(g,.439*i,0.,0.,.039,.172,.184,BLACK)
        box(g,.439*i,.087,0.,.015,.005,.089,GOLD)
        for j in range(7):
            box(g,i*(.19+.071*j),.082,-.042+.015*j,.128,.003,.009,(39,27,30))
        for j in range(5):
            a=i*(.636+.014*j)
            g.tube("ink",(i*.606,.0,.056-.023*j),(a,.04*sin(7*j),.056-.023*j),.017,5,WOOD)
    return g


def yari():
    g=Mesh()
    def p(f,dx=0.):return (dx,cos(ANGLE)*f,sin(ANGLE)*f)
    g.tube("ink",p(.153),p(2.213),R,16,TIMBER)
    g.tube("ink",p(.142),p(.236),.019,14,BLACK)
    for u in (.151,.218,2.192):g.tube("ink",p(u),p(u+.023),.020,10,GOLD)
    for i in (-1.,1.):
        plane(g,[p(0.),p(.133,.032*i),p(.153,.013*i),p(.153)],(211,222,234)if i>0 else(132,157,179))
    return g


def brace(parts,t):
    named={p["name"]:p for p in parts}
    world={};goals={}
    turn=wrist(179,False)[1]@matrix(Z,ANGLE)
    target=TIP+1.484*D+[.161*t,0.,-.00863]
    root=target/SCALE-np.array([.81,-6.63,-.149])@turn
    for b in parts:
        n=b["name"]
        parent=world.get(b["parent"],np.eye(4))
        k=blend(b["keys"][2186],b["keys"][2186],0.)
        if n=="head":
            a=(local_matrix(k)@parent)[:3,:3]@matrix(Z,-.407+.047*t)
            k["q"]=quaternion(a@np.linalg.inv(parent[:3,:3]))
        if n=="upperN":hands(b,named,(local_matrix(k)@parent)[3,:3],root,goals)
        if n in goals:k["q"]=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
        if n=="handN" or (n.startswith(FINGERS)and n[-2]=="N"):
            v=turn
            if n.startswith(FINGERS):v=matrix(X,-(.254 if n.startswith("thumb")else .544)*int(n[-1]))@turn
            k["q"]=quaternion(b["bind"][:3,:3]@v@np.linalg.inv(parent[:3,:3]))
        world[b["id"]]=local_matrix(k)@parent
        yield k


def files():return ["ford_beam.mdl","ford_beam.pm","ford_yari.mdl","ford_yari.pm","ford_brace.mot"]


def build(root):
    save(root,"ford_beam",precise(beam()))
    save(root,"ford_yari",precise(yari()))
    parts=rig("native_chara/town")
    rows=[[]for _ in parts]
    for f in range(63):
        for tr,k in zip(rows,brace(parts,smooth(f,9.,54.))):
            if tr and tr[-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            tr.append(k)
    (root/"ford_brace.mot").write_bytes(motion_bytes(parts,rows))


if __name__=="__main__":build(PROJECT/"resource/native_environment")
