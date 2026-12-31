"""A high white fan over the water, and shafts for the volley."""
from math import pi,sin
import numpy as np
from borders.mesh import Mesh
from court_frames import PROJECT,save
from payroll_props import precise,plane
from sleet_tube import TIMBER,PAPER,BLACK
from truce_sign import grasp,pose,rig,SCALE
from drop_soup_motion import local_matrix,quaternion,smooth,matrix
from ushimo_motion import hands
from foe_fidgets import motion_bytes


def arrow():
    g=Mesh()
    g.tube("ink",(-.735,0.,0.),(-.033,0.,0.),.0085,7,TIMBER)
    g.tube("ink",(-.056,0.,0.),(-.049,0.,0.),.011,8,BLACK)
    for s in (-1.,1.):
        plane(g,[(-.704,0.,0.),(-.724,.024*s,0.),(-.614,.024*s,0.),(-.563,0.,0.)],PAPER)
        plane(g,[(-.058,0.,0.),(-.048,0.,.018*s),(-.036,0.,.018*s),(0.,0.,0.)],BLACK)
        plane(g,[(-.058,0.,0.),(-.048,.018*s,0.),(-.036,.018*s,0.),(0.,0.,0.)],BLACK)
    return g


def signal(parts,base,t):
    world={};targets={}
    bind={b["name"]:b for b in parts}
    wrist0,turn,_,_=grasp(179,False)
    wrist0+=np.array([-.045*t+.097*sin(pi*t),.343*t,-.062*t])/(SCALE*[1.045,1.,1.045])
    for b,k in zip(parts,base):
        n=b["name"];p=world.get(b["parent"],np.eye(4))
        key=k.copy()
        if n=="upperN":hands(b,bind,(local_matrix(k)@p)[3,:3],wrist0,targets)
        if n in targets:key["q"]=quaternion((targets[n]@np.linalg.inv(p))[:3,:3])
        if n=="handN":key["q"]=quaternion(b["bind"][:3,:3]@turn@np.linalg.inv(p[:3,:3]))
        if n=="head":
            head=(local_matrix(k)@p)[:3,:3]@matrix(np.array([0.,0.,1.]),.143*t)
            key["q"]=quaternion(head@np.linalg.inv(p[:3,:3]))
        world[b["id"]]=local_matrix(key)@p
        yield key


def files():return ["ford_arrow.mdl","ford_arrow.pm","ford_signal.mot"]


def build(root):
    save(root,"ford_arrow",precise(arrow()))
    (root/"ford_signal.mot").write_bytes(motion())


def motion():
    parts=rig("native_chara/town")
    base=list(pose(parts,179,False))
    rows=[[]for _ in parts]
    for f in range(75):
        for track,k in zip(rows,signal(parts,base,smooth(f,9.,69.))):
            if track and track[-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            track.append(k)
    return motion_bytes(parts,rows)


if __name__=="__main__":build(PROJECT/'resource/native_environment')
