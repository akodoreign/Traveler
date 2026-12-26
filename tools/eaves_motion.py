"""Action clips on the existing town skeleton. The two kicks are staggered in play."""
from math import sin, pi
import numpy as np

from drop_soup_motion import matrix, local_matrix, quaternion, smooth, unit
from quarry_motion import blend
from motfile import load


def tracks(parts):
    out=[[] for b in parts]
    for i in range(118):
        kick=smooth(i,0,9)-smooth(i,12,22)
        fold=smooth(i,0,6)-smooth(i,6,10)+.53*(smooth(i,12,15)-smooth(i,15,21))
        cover=1. if 24<=i<46 else 1.-smooth(i,46,66) if 46<=i<67 else 0.
        shy=smooth(i,68,78)-smooth(i,84,93)
        grasp=smooth(i,94,108)
        world={}
        for j,b in enumerate(parts):
            name=b["name"]
            key=blend(b["keys"][2186],b["keys"][808],cover)
            if i>=94 or (46<=i<=67):
                key=blend(key,b["keys"][345],grasp if i>=94 else 1.-cover)
            tilt=0.
            if name=="thighN": tilt=1.22*kick
            if name=="shinN": tilt=-1.12*fold
            if name=="footN": tilt=-.52*kick
            if name=="upperF": tilt=.49*kick
            if name=="upperN": tilt=-.55*kick
            if name=="spine": tilt=-.73*shy-.14*cover
            if name=="pelvis":
                key["p"][0]+=4.*kick-4.*shy
                key["p"][2]+=4.2*kick
                if 24<=i<46:
                    key["p"][0]-=5.*sin((i-24)*pi/22.)
            parent=world.get(b["parent"],np.eye(4))
            if tilt:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),tilt)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if out[j] and out[j][-1]["q"]@key["q"]<0.:
                key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            out[j].append(key)
    # Field players carry an additional offset relative to event figures.
    for b,track in zip(parts,out):
        if b["name"]=="pelvis":
            track.extend([dict(k,p=k["p"]-np.array([0.,29.,0.])) for k in track])
        else:
            track.extend(list(track))
    return out


def write_props(project):
    from foe_fidgets import motion_bytes
    from hoshi_roofs import Mesh, write, save
    parts=load(project/"resource/native_chara/town.mot")["parts"]
    root=project/"resource/native_environment"
    write(root/"eaves_action.mot",motion_bytes(parts,tracks(parts)))
    gold=(233,167,70)
    g=Mesh()
    # Burlap tied at the hilt, a plain wood saya and a very short section
    # of blade revealed between the guard and scabbard mouth.
    g.tube("wood",(-.48,0.,0.),(.41,0.,0.),.11,10,col=(171,138,103),squash=.76)
    for x in (-.32,.19):
        g.tube("quilt",(x-.023,0.,0.),(x+.023,0.,0.),.118,10,squash=.78)
    g.tube("wood",(.19,.079,0.),(.30,.165,0.),.052,col=(185,153,121))
    save(root,"eaves_wrap",g)
    g=Mesh()
    g.tube("wood",(-.46,0.,0.),(.106,0.,0.),.049,10,col=(219,169,113),squash=.78)
    for x in (-.46,.091):
        g.tube("wood",(x,0.,0.),(x+.019,0.,0.),.051,10,col=(111,68,45),squash=.78)
    save(root,"eaves_saya",g)
    g=Mesh()
    g.box("white",.03,.115,-.029,.029,-.011,.011,col=(195,233,255),faces="nsewtb")
    g.tube("white",(.03,.031,0.),(.114,.031,0.),.008,6)
    g.tube("wood",(.105,0.,0.),(.136,0.,0.),.071,12,col=(91,79,67))
    g.tube("wood",(.134,0.,0.),(.35,0.,0.),.033,10,col=(197,139,83))
    for x in (.136,.315): g.tube("wood",(x,0.,0.),(x+.025,0.,0.),.037,10,col=gold)
    save(root,"eaves_kakita",g)
    g=Mesh()
    g.tube("wood",(0.,-.83,0.),(0.,.77,0.),.027,col=(195,142,89))
    for y in (-.83,.692): g.tube("wood",(0.,y,0.),(0.,y+.084,0.),.038,col=(96,62,42))
    for i in range(12):
        a,b=i*pi/6.,(i+1)*pi/6.
        g.tube("white",(.073*sin(a),.815+.073*np.cos(a),0.),(.073*sin(b),.815+.073*np.cos(b),0.),.015,6,col=gold)
    g.tube("red",(0.,.68,0.),(.095,.396,0.),.031)
    save(root,"eaves_staff",g)
    g=Mesh()
    for i in range(3):
        g.tube("white",(0.,i*.025,0.),(0.,i*.025+.019,0.),.064,12,col=gold)
    save(root,"eaves_zeni",g)
    g=Mesh()
    for x,y in ((.12,0.),(0.,.115),(.056,.056),(.056,-.056)):
        g.tube("white",(-x,-y,0.),(x,y,0.),.009,6)
    save(root,"eaves_glow",g)
    # Rensei's threat is a full draw, separate from Heaven's Glory.
    g=Mesh()
    g.tube("wood",(-.185,0.,0.),(.105,0.,0.),.027,col=(39,42,55))
    for x in (-.177,-.128,-.083,-.038,.007,.052):
        g.tube("white",(x,0.,0.),(x+.014,0.,0.),.029,col=(183,189,212))
    g.tube("wood",(.101,0.,0.),(.129,0.,0.),.084,12,col=gold)
    g.tube("white",(.128,0.,0.),(.844,-.025,0.),.027,8,col=(207,221,235),squash=.3)
    g.tube("white",(.836,-.025,0.),(1.001,-.049,0.),.019,6,squash=.3)
    g.tube("white",(.128,.021,0.),(.852,-.003,0.),.008,6)
    save(root,"eaves_edge",g)
