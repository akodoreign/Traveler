"""The first cup in Lady Sanae's rooms."""
import numpy as np
from challenge_art import PROJECT
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands


def motions():
    """Rest both hands on the lap, receive a cup between the palms and bow."""
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[]for b in parts]
    for i in range(121):
        reach=smooth(i,0,33)-smooth(i,78,98)
        lift=smooth(i,33,65)-smooth(i,67,80)
        bow=smooth(i,99,120)
        lean=.052+.142*reach-.066*lift+.279*bow
        head=.091+.108*reach+.086*bow
        center=(17.+24.*reach-6.*lift+6.*bow,21.+16.*reach+10.*lift-2.*bow)
        gap=9.-4.85*reach
        world={};goals={}
        for j,b in enumerate(parts):
            p=world.get(b["parent"],np.eye(4))
            name=b["name"]
            base=b["keys"][2360]
            key=blend(base,base,0.)
            t={"spine":-lean,"head":-head}.get(name,0.)
            if t:
                a=(local_matrix(key)@p)[:3,:3]
                rot=a@matrix(np.array([0.,0.,1.]),t)@np.linalg.inv(p[:3,:3])
                key["q"]=quaternion(rot/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                loc=(local_matrix(key)@p)[3,:3]
                hands(b,named,loc,np.array([*center,gap*(1 if name[-1]=="F" else -1)]),goals)
            if name in goals:key["q"]=quaternion((goals[name]@np.linalg.inv(p))[:3,:3])
            if rows[j] and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@p
            rows[j].append(key)
    return motion_bytes(parts,rows)



def build(root):
    write(root/"sanae_greeting.mot",motions())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
