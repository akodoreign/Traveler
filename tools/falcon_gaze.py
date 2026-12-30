"""Track the concealed strokes through two columns, then look up."""
import numpy as np
from court_frames import PROJECT
from drop_soup_motion import local_matrix,smooth,matrix,quaternion
from foe_fidgets import motion_bytes
from kitsuki_hands import Y,Z
from quarry_motion import blend
from valley_hands import rig


def pose(parts,f):
    world={}
    incline=smooth(f,1.,28.)-.922*smooth(f,141.,171.)
    first=smooth(f,32.,53.)
    jump=smooth(f,54.,65.)
    second=smooth(f,66.,89.)
    still=smooth(f,93.,129.)
    drop=first-jump+second-.73*still
    drift=.123*first-.339*jump+.022*second+.236*still
    for b in parts:
        n=b['name']
        parent=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][2186],b['keys'][2186],0.)
        if n in ('spine','head'):
            pitch=(-.251*incline-.163*drop if n=='head'else -.127*incline)
            yaw=drift if n=='head'else .022*incline
            w=(local_matrix(k)@parent)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            k['q']=quaternion((w@np.linalg.inv(parent[:3,:3]))/np.array(k['s'])[:,None])
        world[b['id']]=local_matrix(k)@parent
        yield k


def files():
    return ['falcon_reading.mot']


def build(root):
    parts=rig("native_chara/town")
    tracks=[[]for b in parts]
    for f in range(175):
        for tr,k in zip(tracks,pose(parts,f)):
            if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
            tr.append(k)
    (root/'falcon_reading.mot').write_bytes(motion_bytes(parts,tracks))


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
