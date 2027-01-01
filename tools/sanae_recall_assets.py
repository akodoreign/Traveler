"""The Crane lady collects the folded fan and tied dispatches from a lacquer stand."""
from pathlib import Path
import sys
import numpy as np

from borders.mesh import Mesh
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from drop_soup_motion import local_matrix, matrix, quaternion, smooth
from human_fit import motion
from kitsuki_hands import X, Y, Z, FINGERS
from port_cargo_assets import box
from river_charge_assets import art

BLUE=(29,62,99)
CLOUD=(128,195,210)
LACQUER=(45,20,18)
VERMILION=(149,43,27)
GOLD=(210,157,64)
SILK=(246,226,179)
DARK=(20,27,40)
SCALE=np.array([.943,.963,.943])*.01125
FLOOR=.00464
TOP=.598
GRIP=.738
END=166


def rod(g,a,b,r,col,y=0.,z=0.):
    g.tube("ink",(a,y,z),(b,y,z),r,20,col=col)


def fan():
    g=Mesh()
    rod(g,-.065,.056,.0122,BLUE)
    for x in (-.064,-.054,.044,.051):rod(g,x,x+.003,.0129,GOLD)
    g.tube("ink",(-.054,-.014,0.),(-.054,.014,0.),.0061,12,col=GOLD)
    # A line of folded cream paper, a narrow edge of the Crane blue,
    # and the two polished outer ribs.
    for n in range(-5,6):
        for a,b,c in ((.053,.085,BLUE),(.084,.177,SILK),(.177,.189,GOLD),(.189,.205,CLOUD)):
            g.tube("ink",(a,0.,n*.0016*(1.+11.*(a-.053))),
                         (b,0.,n*.0016*(1.+11.*(b-.053))),.0032,10,col=c)
    for s in (-1,1):
        box(g,.131,.007*s-.0045,0.,.156,.009,.021,BLUE)
        box(g,.177,.0115*s-.0006,0.,.004,.0012,.022,GOLD)
        for n,w in enumerate((.006,.014,.01)):
            box(g,.146+.0036*n,.0116*s-.0006,0.,.004,.0012,w,CLOUD)
    return g


def scrolls():
    # Both rolls hang from the braid in her left hand.
    g=Mesh()
    rod(g,-.061,.061,.0122,BLUE)
    for sign in (-1,1):
        x=.056*sign
        rod(g,x-.004,x+.004,.013,GOLD)
        for side in (-1,1):
            g.tube("ink",(x,0.,0.),(x,-.082,-.037+.021*side),.0032,9,col=VERMILION)
    for side in (-1,1):
        z=side*.021-.037
        length=.126+side*.019
        rod(g,-length,length,.0198,SILK,-.082,z)
        rod(g,-length-.016,length+.016,.009,LACQUER,-.082,z)
        for sign in (-1,1):
            x=sign*.056
            rod(g,x-.004,x+.004,.0206,VERMILION,-.082,z)
            x=sign*(length-.013)
            rod(g,x-.010,x+.01,.0204,BLUE,-.082,z)
            rod(g,x-.002,x+.002,.0208,GOLD,-.082,z)
    return g


def desk():
    g=Mesh()
    box(g,.311,TOP-.031,0.,.326,.031,.802,LACQUER)
    box(g,.311,TOP-.023,0.,.327,.004,.803,GOLD)
    box(g,.311,TOP-.001,0.,.313,.002,.784,VERMILION)
    for sign in (-1,1):
        for side in (-1,1):
            x=.311+sign*.118
            z=side*.34
            box(g,x,0.,z,.045,TOP-.03,.045,LACQUER)
            box(g,x,.021,z,.047,.009,.047,GOLD)
            box(g,x,.483,z,.05,.078,.05,VERMILION)
        box(g,.311,.064,.34*sign,.25,.027,.03,LACQUER)
        box(g,.311,.518,.34*sign,.25,.037,.03,LACQUER)
    # Individually slotted rests. Leave the space under each grip open.
    for z,h in ((-.128,.0122),(-.294,.0115)):
        box(g,.287,TOP,z,.064,GRIP-h-TOP,.012,BLUE)
        box(g,.287,TOP,z,.067,.006,.016,GOLD)
        for s in (-1,1):
            box(g,.287+s*.027,GRIP-h,z,.009,.019,.012,GOLD)
    for z in (.094,.240):
        box(g,.324,TOP,z,.098,GRIP-.1018-TOP,.022,BLUE)
        box(g,.324,TOP,z,.107,.006,.026,GOLD)
    return g


def grasp(s):
    # Crosswise grip keeps the hanging silks behind the rolls.
    return matrix(X,.91*s)@matrix(Y,-s*np.pi*.5)


def fingers(f,s):
    start=61 if s<0 else 100
    close=smooth(f,start-16,start-3)
    reach_in=smooth(f,start-48,start-16)
    lift=smooth(f,start,start+35)
    roll=smooth(f,124,161)
    shift=lift if s>0 else roll
    center=np.array([.287-.029*shift,GRIP+.133*lift+.018*shift,s*(.167-.016*shift)])
    center+=np.array([-.152,.077,.066*s])*(1.-reach_in)
    wrist=center-np.array([0.,-.0356,-s*.0259])@grasp(s)
    wrist+=np.array([-.038,0.,.01*s])*(1.-close)
    return wrist/SCALE-[0.,FLOOR/SCALE[1],0.],close


def pose(parts,named,f):
    world={};goals={};keys=[]
    hands={s:fingers(f,s) for s in (-1,1)}
    lean=smooth(f,14,45)-smooth(f,115,153)
    glance=smooth(f,73,96)
    for b in parts:
        n=b["name"]
        p=world.get(b["parent"],np.eye(4))
        k=dict(b["keys"][2186])
        if n in ("spine","head"):
            turn=matrix(Z,-.027-.369*lean)
            if n=="head":
                turn=matrix(Z,-.248*lean+.075*smooth(f,144,162))
                turn=turn@matrix(Y,(.268-.546*glance)*lean)
            k["q"]=quaternion((local_matrix(k)@p)[:3,:3]@turn@p[:3,:3].T)
        if n.startswith("upper"):
            s=-1 if n.endswith("N") else 1
            reach(b,named,(local_matrix(k)@p)[3,:3],hands[s][0],goals,np.array([-.55,-.8,.54*s]))
        if n in goals:k["q"]=quaternion((goals[n]@np.linalg.inv(p))[:3,:3])
        if n.startswith(FINGERS):
            s=-1 if n[-2]=="N" else 1
            t=hands[s][1]
            # Oppose the thumb before the other four fingers slide below.
            if n.startswith("thumb"):t=smooth(f,19 if s<0 else 58,34 if s<0 else 73)
            bend=dict(index=.776,middle=.833,ring=.773,little=.717,thumb=.87)[n[:-2]]
            curl=.14+(bend-.14)*t
            if n.startswith("thumb") and n.endswith("1"):
                k["p"]=k["p"]+np.array([0.,.741*t,-.96*s*t])@grasp(s)@p[:3,:3].T
            k["q"]=quaternion(b["bind"][:3,:3]@matrix(X,s*curl*int(n[-1]))@grasp(s)@p[:3,:3].T)
        if n.startswith("hand"):
            k["q"]=quaternion(b["bind"][:3,:3]@grasp(-1 if n.endswith("N") else 1)@p[:3,:3].T)
        world[b["id"]]=local_matrix(k)@p
        keys.append(k)
    return keys,{b["name"]:world[b["id"]] for b in parts}


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    for k,fn in (("fan",fan),("scrolls",scrolls),("stand",desk)):
        art(folder,"sanae_"+k,fn())
    parts=motion("native_chara/town")
    named={b["name"]:b for b in parts}
    rows=(pose(parts,named,f)[0] for f in range(END+1))
    (folder/"sanae_reach.mot").write_bytes(bank(parts,rows))


if __name__=="__main__":
    build(Path(sys.argv[1]))
