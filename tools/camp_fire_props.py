"""The generals' gestures and the Crane runner's report."""
import numpy as np

from borders.mesh import Mesh
from court_frames import PROJECT, save
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from fallen_maps_props import line, disk
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from payroll_props import box, precise
from quarry_motion import blend
from ushimo_motion import hands


def dispatch():
    g=Mesh()
    # A long half sheet, folded in thirds and secured by a small vermilion seal.
    for i in range(3):
        z=.091*(i-1)
        box(g,0,.004+.001*i,z,.187,.009,.092,(251,218-i*5,147))
        box(g,0,.010+.001*i,z-.046,.187,.002,.002,(177,118,51))
    ink=(55,32,19)
    for col,total in enumerate((4,6,5,7,5)):
        x=.054-col*.027
        for j in range(total):
            z=.101-j*.025
            for k in (0,1,2):
                tilt=.003*((j+k+col)%3-1)
                v=.014+.001*(z>.046)
                line(g,(x-.008,v,z+.005-k*.005),(x+.006,v,z+.005-k*.005+tilt),.0013,ink)
            line(g,(x+.001,v,z+.007),(x-.003,v,z-.008),.0014,ink)
    disk(g,-.058,.013,-.092,.013,.013,(176,29,16))
    line(g,(-.066,.015,-.095),(-.052,.015,-.087),.002,(251,212,132))
    return g


def motion():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for i in range(384):
        act,f=divmod(i,96)
        lift=smooth(f,4,32)
        pull=smooth(f,43,68)-smooth(f,77,95)
        nod=smooth(f,23,57)-smooth(f,62,89)
        world,goals={},{}
        for j,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            tilt={"spine":-.034*lift-.078*nod,
                  "head":(-.25*lift+.21*smooth(f,70,95) if act==0 else -.145*nod)}.get(n)
            if tilt:
                mat=(local_matrix(key)@parent)[:3,:3]
                desired=mat@matrix(np.array([0.,0.,1.]),tilt)
                relative=desired@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(relative/np.array(key["s"])[:,None])
            if n in ("upperF","upperN"):
                side=1. if n=="upperF" else -1.
                p=(local_matrix(key)@parent)[3,:3]
                if act==0:
                    # Steady the breastplate, then draw its fastening tight.
                    a=(16.+2.*nod,86.+side*4.+pull*3.,8.+7.*pull)
                elif act==1:
                    a=(21.+7.*nod,83.+3.*nod,13.) if side<0 else (5.,61.,17.)
                elif act==2:
                    a=(15.+22.*nod,84.+7.*nod,11.) if side>0 else (12.,70.,16.)
                else:
                    a=(15.,77.,12.) if side>0 else (18.+11.*nod,87.+8.*nod,16.)
                goal=np.array([a[0],a[1],side*a[2]])
                rest=np.array([5.,62.,side*17.])
                hands(b,named,p,rest+(goal-rest)*lift,goals)
            if n in goals:
                key["q"]=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[j].append(key)
    return motion_bytes(parts,rows)


def build(root):
    save(root,"crane_dispatch",precise(dispatch()))
    write(root/"crane_command.mot",motion())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
