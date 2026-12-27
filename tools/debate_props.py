"""An illuminated Akodo's Leadership and motions for both court appearances."""
from math import cos, pi, sin
import numpy as np

from borders.mesh import Mesh
from court_frames import save, PROJECT, DARK, CREAM, GOLD, RED
from seal_props import box, PEARL, LACQUER
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from quarry_motion import blend
from ushimo_motion import hands


def book():
    m=Mesh()
    indigo=(51,43,68)
    box(m,0.,0.,0.,.461,.336,.015,indigo)
    for i in range(5):
        box(m,0.,0.,.015+.009*i,.443,.318,.009,PEARL if i%2 else CREAM)
    box(m,0.,0.,.06,.461,.336,.018,indigo)
    box(m,0.,0.,.079,.432,.305,.01,GOLD)
    box(m,0.,0.,.089,.399,.274,.011,LACQUER)
    for x in (-.193,.193):
        for z in (-.134,.134):
            box(m,x,z,.102,.045,.042,.012,GOLD)
    for i in range(7): box(m,-.223,.128-.043*i,.003,.023,.018,.112,CREAM)
    for i in range(12):
        a=i*pi/6.
        m.tube("ink",(.058*cos(a),.112,.058*sin(a)),(.114*cos(a),.112,.114*sin(a)),.009,6,GOLD)
    for i,col in enumerate([GOLD,RED,GOLD]):
        m.tube("ink",(0.,.101+i*.012,0.),(0.,.113+i*.012,0.),.072-.023*i,18,col)
    return m


def tracks(parts):
    """Two exchanges of claims, Kafu's empty belt, then pass the book.
    The giver is on the 0.5 m dais. The receiver is on the main floor.
    """
    named={b["name"]:b for b in parts}
    rows=[[] for b in parts]
    for t in range(280):
        act=t//40
        # 0 Matsu. 1 Shizue. 2 Kafu. 3 Karo. 4 Shizue. 5 hesitation. 6 Matsu reacts.
        player=act in (1,4,5)
        u=smooth(t%40,1,32)
        arc=sin(pi*u)
        world,aim={},{}
        for i,b in enumerate(parts):
            name=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            bend=0.
            if name=="spine": bend=(-.14,-.08,-.11,-.76,.04,-.16,.056)[act]*u
            if name=="head": bend=(.24,.19,-.44,-.22,.33,-.34,.33)[act]*u
            if bend:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),bend)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                side=np.sign(shoulder[2])
                dest=(5.,48.,19.*side)
                if act==0 and side>0: dest=(33.,76.+5.*arc,20.)
                if act==1 and side<0: dest=(22.,82.+4.*arc,-3.)
                if act==2 and side>0: dest=(13.,61.,12.)
                if act==5: dest=(14.,61.,9.*side)
                if act==6 and side>0: dest=(18.,87.+4.*arc,11.)
                if act==3: goal=(17.+15.*u,70.-24.*u+2.*arc,side*9.)
                elif act==4: goal=(17.+7.*u,69.+27.*u,side*12.)
                else:
                    start=np.array([5.,46.,18.*side])
                    goal=start+(np.array(dest)-start)*u
                hands(b,named,shoulder,np.array(goal),aim)
            if name in aim:
                local=aim[name]@np.linalg.inv(parent)
                key["q"]=quaternion(local[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.: key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            if player and name=="pelvis": key["p"][1]-=29.
            rows[i].append(key)
    return rows


if __name__=="__main__":
    from foe_fidgets import motion_bytes
    from hoshi_roofs import write
    from motfile import load

    root=PROJECT/"resource/native_environment"
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    save(root,"akodo_leadership",book())
    write(root/"akodo_debate.mot",motion_bytes(parts,tracks(parts)))
