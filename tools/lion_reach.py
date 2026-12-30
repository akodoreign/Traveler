"""Seated play, a hand stopping over the winning liberty, and three captures."""
from math import cos,sin,pi
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np

from court_frames import PROJECT
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from human_fit import read
from motfile import load
from quarry_motion import blend
from ushimo_motion import hands
from kitsuki_hands import X,Y,Z,orientation,FINGERS

# Both players face +X in the shared bind space. The last axis is mirrored
# when they face one another.
DRESS=[(.01125*np.array([1.005,.9265,1.035]),1.045),
       (.01125*np.array([.965,.962,.975]),1.)]
SEATS=(.501,.463)
SUPPLY=np.array([[.277,.2825,.147],[.239,.2825,.147]])
STONES=np.array([[.072,.30185,.323],[.144,.30185,.287],[0.,.30185,.359]])
CAPTURES=np.array([[.108,.30185,.359],[.072,.30185,.359],[.036,.30185,.359]])
TAKEN=np.array([[.286,.2825,.142],[.256,.2825,.119],[.255,.2825,.175]])

def slide(left,right,s):
    # Lift clear of the surrounding stones before crossing their row.
    u=smooth(s,0.,1.)
    v=smooth(s,.12,.88)
    return (1.-v)*left+v*right+Y*(.256*u*(1.-u))

def target(lord,f):
    idle=np.array([.148,.355,.169])
    # Each player's local axes run from their seat toward the board.
    delta=(SEATS[lord]-.359)*Z
    first=STONES[0]+delta
    if f<16:return slide(idle,SUPPLY[0],f/16)
    if f<42:return slide(SUPPLY[0],first,(f-16.)/26.)
    if f<49:return first
    if f<66:return slide(first,idle,(f-49.)/17.)
    if f<78:return slide(idle,SUPPLY[1],(f-66.)/12.)
    if f<98:return slide(SUPPLY[1],STONES[2]+delta+(.055 if not lord else .021)*Y,(f-78.)/20.)
    end=STONES[2 if lord else 1]+delta
    if f<119:
        if not lord and f<104:return STONES[2]+delta+.055*Y
        if lord:return end+.021*Y*(1.-smooth(f,98.,119.))
        v=smooth(f,104.,115.)
        return end*v+(1.-v)*(STONES[2]+delta)+.055*Y*(1.-smooth(f,115.,119.))
    if f<125:return end
    if not lord:return slide(end,idle,(f-125)/20.)
    start=end
    for j in range(3):
        t=f-125-j*39
        if t<17:return slide(start,CAPTURES[j]+delta,t/17.)
        if t<20:return CAPTURES[j]+delta
        if t<36:return slide(CAPTURES[j]+delta,TAKEN[j],(t-20.)/16.)
        if t<39:return TAKEN[j]
        start=TAKEN[j]
    return slide(start,idle,(f-242.)/17.)

def pose(parts,f,lord):
    bind={b['name']:b for b in parts}
    scale,width=DRESS[lord]
    talk=smooth(f,260.,288.)
    smile=smooth(f,289.,326.)
    goal={}
    hold=target(lord,f)
    tip=hold+np.array([.0,(.00583 if lord else .01642),-.0075])
    # Palm-down, with the index and middle finger straddling the stone.
    basis=orientation([.50,-.865,.015],[0.,-1.,0.])@matrix(X,.408)
    grip=[.81,-8.05,-.149]
    wrist=(np.array([tip[2],tip[1],-tip[0]])/scale-np.array(grip)@basis)/[width,1.,width]
    world={}
    keys=[]
    for b in parts:
        n=b['name']
        p=world.get(b['parent'],np.eye(4))
        k=blend(b['keys'][162],b['keys'][162],.0)
        if n in ('head','spine'):
            head=n=='head'
            bow=smooth(hold[2],.201,.354)
            side=smooth(hold[0],.055,.194)
            yaw=(.256*side-.044 if head else .183*side)*(1.-talk)
            pitch=((-0.19-.106*bow)+.527*talk-.066*smile if head else .14-.166*bow+.13*talk)
            mat=(local_matrix(k)@p)[:3,:3]@matrix(Z,pitch)@matrix(Y,yaw)
            k['q']=quaternion(mat@np.linalg.inv(p[:3,:3]))
        if n.startswith('foot'):
            mat=b['bind'][:3,:3]@matrix(Z,-1.846 if lord else -2.086)
            k['q']=quaternion(mat@np.linalg.inv(p[:3,:3]))
        if n.startswith('upper'):
            a=(local_matrix(k)@p)[3,:3]
            hands(b,bind,a,wrist if n=='upperN'else np.array([15.,20.,12.]),goal)
        if n in goal:k['q']=quaternion((goal[n]@np.linalg.inv(p))[:3,:3])
        if n=='handN' or ('N'in n and n.startswith(FINGERS)):
            rot=basis
            if n.startswith(('little','ring')):
                rot=matrix(X,-1.07*int(n[-1]))@basis
            if n.startswith('thumb'):
                rot=matrix(X,-.076*int(n[-1]))@basis
            k['q']=quaternion(b['bind'][:3,:3]@rot@np.linalg.inv(p[:3,:3]))
        world[b['id']]=local_matrix(k)@p
        keys.append(k)
    return keys

def motion():
    with TemporaryDirectory()as folder:
        file=Path(folder)/'town.mot'
        file.write_bytes(read('resource/native_chara/town.mot'))
        parts=load(file)['parts']
    tracks=[[]for _ in parts]
    for lord in (False,True):
        for f in range(328):
            for tr,k in zip(tracks,pose(parts,f,lord)):
                if tr and tr[-1]['q']@k['q']<0:k['q']=-k['q']
                tr.append(k)
    return motion_bytes(parts,tracks)

def build(root):
    (root/'lion_go_hand.mot').write_bytes(motion())
if __name__=='__main__':build(PROJECT/'resource/native_environment')
