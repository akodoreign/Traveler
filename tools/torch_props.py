"""Hand torches and the scorched remains at Mitsuhide's torii."""
from math import sin, cos, pi
from random import Random

from borders.mesh import Mesh
from court_frames import PROJECT, save
from hoshi_roofs import write

ROOT=PROJECT/"resource/native_environment"


def brand():
    g=Mesh()
    for y,h,r,c in [(-.265,.509,.022,(124,78,43)),(.312,.338,.027,(206,162,91)),
                      (.336,.514,.048,(63,40,31)),(.432,.506,.056,(97,59,32))]:
        g.tube("ink",(0,y,0),(0,h,0),r,k=9,col=c)
    for i in range(5):
        t=i*2*pi/5
        x,z=cos(t)*.048,sin(t)*.048
        g.tube("ink",(x*.48,.336,z*.48),(x,.524+.024*sin(3*t),z),.017,
               col=(65,40,31) if i%2 else (194,85,23))
    for i in range(3):
        y=.363+.026*i
        g.tube("ink",(0,y,0),(0,y+.016,0),.054,col=(197,135,72))
    return g


def flare():
    g=Mesh()
    for x,z,w,h,bend in ((0.,.0,.084,.38,.068),(-.04,.028,.048,.247,-.11),(.057,-.03,.061,.229,-.014)):
        ring=[];tint=[];tri=[]
        for j,(r,a,c) in enumerate(((.45,.0,(246,58,7)),(1.,.18,(255,202,35)),
                                  (.63,.44,(255,145,8)),(.36,.73,(254,80,2)),(.016,1.,(221,45,0)))):
            for i in range(9):
                t=i*2*pi/9
                ring.append((x+w*r*cos(t)+bend*(a*a-.35*sin(pi*a)),h*a,z+w*r*sin(t)))
                tint.append(c)
                if j:
                    l=(j-1)*9+i;n=(j-1)*9+(i+1)%9
                    tri.extend([(l,l+9,n),(n,l+9,n+9)])
        g.tris("ink",ring,tri,[(.5,.5)]*len(ring),tint)
    return g


def aftermath():
    g=Mesh()
    rnd=Random(139)
    for sign in (-1,1):
        x=sign*1.49
        g.tube("stone",(x,0,0),(x,.10,0),.435,k=13,col=(131,126,128))
        top=.29 if sign<0 else .49
        g.tube("ink",(x,.095,0),(x,top,0),.272,k=11,col=(52,41,38))
        for i in range(12):
            t=i*pi/6
            a,b=cos(t)*.199,sin(t)*.199
            g.tube("ink",(x+a,.138,b),(x+a*1.075,top+rnd.uniform(-.04,.31),b*1.08),.064,k=5,
                   col=rnd.choice([(59,39,30),(98,74,54),(38,33,32)]))
    for i in range(77):
        x=rnd.uniform(-2.56,2.37);z=rnd.uniform(-.673,.855)
        r=rnd.uniform(.057,.423)
        # Loose coals, crumbled charcoal and fine ash along the snow line.
        ring=[(x+r*cos(t)*rnd.uniform(.41,1.39),.004+rnd.random()*.011,
               z+r*sin(t)*rnd.uniform(.37,.88)) for t in (j*pi/4 for j in range(8))]
        ring.append((x+r*.17,rnd.uniform(.026,.082),z))
        shade=rnd.choice([(54,48,45),(89,76,72),(128,115,119),(35,34,38)])
        bright=[rnd.uniform(.51,.89) for _ in range(9)]
        g.tris("ink",ring,[(j,8,(j+1)%8) for j in range(8)],[(.5,.5)]*9,
               [tuple(c*t for c in shade) for t in bright])
    for i in range(14):
        x=rnd.uniform(-2.35,1.272);z=rnd.uniform(.02,.84)
        g.tube("ink",(x,.06,z),(x+rnd.uniform(.31,1.04),.095,z-rnd.uniform(-.134,.23)),
               rnd.uniform(.021,.087),k=6,col=rnd.choice([(48,37,32),(101,80,66),(91,71,57)]))
    return g


def bank():
    import numpy as np
    from drop_soup_motion import local_matrix, matrix, quaternion, aim, unit, smooth
    from quarry_motion import blend
    from motfile import load
    from foe_fidgets import motion_bytes
    parts=load(PROJECT/"resource/native_chara/town.mot")["parts"]
    named={b["name"]:b for b in parts}
    # Keep the same hand shape as the shared polearm grip. The relaxed
    # fingers in town.mot remain for the unarmed figures from frame 132.
    fingers={p["name"]:p["keys"][0]["q"] for p in
             load(PROJECT/"resource/native_chara/motion_pole.mot")["parts"]
             if p["name"][-2:-1]=="N" and p["name"][-1].isdigit()}
    rows=[[] for _ in parts]
    for frame in range(190):
        # At and after 132 use the relaxed, unarmed town stance. An appeal
        # raises an open hand without asking the equipment rig for a weapon.
        appeal=smooth(frame,152,189)
        breath=.014*sin((frame-132)*pi/24.) if frame>=132 else 0.
        lower=smooth(frame,0,32)-smooth(frame,32,54)
        glance=smooth(frame,54,79)-smooth(frame,79,101)
        raise_=smooth(frame,101,131)
        world,targets={},{}
        for i,b in enumerate(parts):
            parent=world.get(b["parent"],np.eye(4))
            key=blend(b["keys"][2186],b["keys"][2186],0.)
            n=b["name"]
            bend={"neck":-.16*glance,"head":-.38*glance+.08*raise_,"spine":-.089*glance-.051*lower}.get(n)
            if frame>=132:
                bend={"spine":breath-.055*appeal,"neck":-.042*appeal,"head":.058*appeal}.get(n)
            if bend:
                w=(local_matrix(key)@parent)[:3,:3]
                local=w@matrix(np.array([0.,0.,1.]),bend)@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            if n=="upperN" and (frame<132 or frame>=152):
                shoulder=(local_matrix(key)@parent)[3,:3]
                a,w=named["foreN"],named["handN"]
                grip=np.array([20.-6*raise_+1.9*lower,98.-26*lower+16*raise_-5*glance,-22.])
                if frame>=152:grip=np.array([3.7+21.*appeal,62.9+23.*appeal,-16.36-4.69*appeal])
                axis=unit(grip-shoulder)
                arm=np.linalg.norm(a["bind"][3,:3]-b["bind"][3,:3])
                fore=np.linalg.norm(w["bind"][3,:3]-a["bind"][3,:3])
                reach=min(arm+fore-.01,np.linalg.norm(grip-shoulder))
                along=(arm**2+reach**2-fore**2)/(2*reach)
                pole=np.array([-.73,-.47,-.58])
                elbow=shoulder+axis*along+unit(pole-axis*(pole@axis))*np.sqrt(arm**2-along**2)
                targets[n]=aim(b,a,shoulder,elbow)
                targets[a["name"]]=aim(a,w,elbow,shoulder+axis*reach)
            if n in targets:
                key["q"]=quaternion((targets[n]@np.linalg.inv(parent))[:3,:3])
            if frame<132 and n in fingers:
                key["q"]=fingers[n]
            if frame<132 and n=="handN":
                # The thumb end of the grip tracks the upright shaft.
                w=(local_matrix(key)@parent)[:3,:3]
                tilt=.113+lower*1.03
                axis=np.array([sin(tilt),cos(tilt),0.])
                rot=matrix(np.cross(w[2],axis),np.arccos(np.clip(unit(w[2])@axis,-1.,1.)))
                local=w@rot@np.linalg.inv(parent[:3,:3])
                key["q"]=quaternion(local/np.array(key["s"])[:,None])
            world[b["id"]]=local_matrix(key)@parent
            rows[i].append(key)
    # Release the shaft just as it starts to travel. The arm follows through
    # while the fingers extend first, then relax beside the other hand.
    for b,row in zip(parts,rows):
        for i in range(48):
            if b["name"] in fingers:
                key=blend(row[131],row[142],smooth(i,0,8))
            elif i<=24:
                key=blend(row[131],row[189],smooth(i,2,24))
            else:
                key=blend(row[189],row[142],smooth(i,24,47))
            row.append(key)
    return motion_bytes(parts,rows)


if __name__=="__main__":
    for key,asset in (("brand",brand()),("flame",flare()),("ruins",aftermath())):
        save(ROOT,"mitsuhide_"+key,asset)
    write(ROOT/"mitsuhide_brand.mot",bank())
