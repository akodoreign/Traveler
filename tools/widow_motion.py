"""Widow Hana thanks the person who walked ahead of her to the lantern."""
import numpy as np
from court_frames import PROJECT
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands


def pose():
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    rows=[[] for _ in parts]
    for step in range(270):
        hana=step<135
        f=step if hana else step-135
        lean=smooth(f,6,47)-smooth(f,92,123)
        # Two distinct light touches at 685 and 1145 ms, then she lets go.
        lift=smooth(f,8,35)-smooth(f,86,121)
        pat=(smooth(f,34,47)-smooth(f,51,64)+smooth(f,69,80)-smooth(f,84,97))
        bow=smooth(f,41,70)-smooth(f,88,119)
        world,goals={},{}
        for i,b in enumerate(parts):
            n=b["name"]
            parent=world.get(b["parent"],np.eye(4))
            base=b["keys"][2186]
            key=blend(base,base,0.)
            tilt={"spine":(-.06-.14*lean if hana else -.076*bow),
                  "head":(-.115*lean if hana else -.141*bow)}.get(n)
            if tilt:
                mat=(local_matrix(key)@parent)[:3,:3]
                desired=mat@matrix(np.array([0.,0.,1.]),tilt)
                relative=desired@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(relative/np.array(key["s"])[:,None])
            if n==("upperF" if hana else "upperN"):
                shoulder=(local_matrix(key)@parent)[3,:3]
                if hana:
                    target=[5.+31.8*lift,62.+39.8*lift-10.4*pat,15.+4.35*lift]
                else:
                    target=[4.+20.*lift,62.+24.2*lift,-14.-3.4*lift]
                hands(b,named,shoulder,np.array(target),goals)
            if n in goals:
                key["q"]=quaternion((goals[n]@np.linalg.inv(parent))[:3,:3])
            if rows[i] and rows[i][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    return motion_bytes(parts,rows)


def build(root):
    write(root/"widow_hana.mot",pose())


if __name__=="__main__":
    build(PROJECT/"resource/native_environment")
