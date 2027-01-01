"""Fit the quarry belt throw to each town opponent without changing the quarry bank."""
from functools import lru_cache
from pathlib import Path
import sys

import numpy as np
import human_fit as h
from borrowed_body_assets import bank
from broken_shrine_assets import reach
from drop_soup_motion import local_matrix,matrix,quaternion,smooth
from kitsuki_hands import X,Y,Z,orientation
from quarry_motion import blend
from root_walk import legs

BASE="native_environment/quarry_sumai"
NEW="native_environment/quick_throw"
SCOUT="trav_natsuko"
FOES=("side_veteran","side_h_archer","side_h_fisherman","side_h_engineer",
      "side_h_veteran","side_h_scout","side_h_sapper")
COUNT=86
GAP=.382
# Surface of each belt from the front of the jacket at hip height.
BELT=((.093,.111),(.104,.125),(.114,.129),(.078,.101),(.085,.108),(.112,.116),(.102,.121),(.079,.098))
# Fingertip clearance in millimetres, measured against the left and right
# folds of the other traveler's sash (positive extends the reach).
REACH=((7.3,5.2),(-14.9,-13.6),(-39.3,-39.4),(-12.5,-14.6),(-4.8,-8.2),(-7.8,-11.4),(-24.2,-29.9))
COUNTER=((-66.,-38.3),(-68.8,-41.9),(-63.9,-35.4),(-66.2,-38.2),(-68.9,-42.1),(-66.2,-38.1),(-60.1,-34.9))
PARTS=h.motion(BASE)
NAMED={b["name"]:b for b in PARTS}


def scale(who):
    name=(SCOUT,*FOES)[who]
    w=1.075 if not who else 1.
    return .01125*np.array(h.table("native_chara/roster.json")[name]["proportions"])*[w,1.,w]


def layout():
    # One matched pair for each result. The barracks veteran keeps his
    # footing on the rebound instead of tossing Natsuko into the dirt.
    for i in range(1,8):
        for won in (True,False):
            yield 0,i,"taker" if won else "fall"
            yield i,0,"fall" if won else "taker"
    yield 0,1,"bounce"
    yield 1,0,"wall"


def turn(a,b,t):
    out=a*(1.-t)+(b if a@b>=0 else -b)*t
    return out/np.linalg.norm(out)


def pose(who,other,kind,f,heel=0.):
    down=kind=="fall"
    grab=kind in ("taker","bounce")
    body=scale(who)
    f=int(round(np.interp(f,[0,13,17,32,COUNT-1],[0,13,13,32,COUNT-1])))
    # Reuse the quarry crouch and fall, holding the grip briefly before
    # the lift. Return via the separate prone-to-standing recovery.
    step=f if f<=50 else f+20
    t=(30 if down else 140)+step
    pull=smooth(f,0.,12.)-smooth(f,18.,29.)
    catch=smooth(f,0.,11.)-smooth(f,19.,28.)
    settle=smooth(f,16.,33.)-smooth(f,54.,77.)
    toss=smooth(f,17.,23.)-smooth(f,23.,37.)
    if kind=="wall":t=140
    if kind=="bounce":t=min(t,155) if f<21 else max(140,155-(f-21))
    keys,out,world=[],{},{}
    for b in PARTS:
        n=b["name"]
        key=blend(b["keys"][t],b["keys"][t],0.)
        parent=world.get(b["parent"],np.eye(4))
        s=-1. if n.endswith("N") else 1.
        if n=="pelvis":
            p=key["p"]
            if down:
                p[0]-=14.*settle
                p[1]-=1.7*(1.-settle)
                p[1]+=5.5*toss
            else:
                p[0]+=4.*pull
                p[1]-=2.36
                if kind=="bounce":p[0]-=19.*settle
        if n.startswith("thigh"):
            # Long hems enclose both legs. Keep the brace inside the cloth.
            if who in (1,3,4,7):
                ankle=np.array([-.026 if s<0 else -.049,0.,.058*s])/body+Y*5.995
            else:
                ankle=np.array([.018 if s<0 else -.098,0.,.137*s])/body+Y*5.995
            ankle[1]-=heel
            if kind=="bounce":
                first=smooth(f,18.,28.)-smooth(f,63.,74.)
                second=smooth(f,26.,37.)-smooth(f,52.,63.)
                ankle[0]-=19.*(first if s>0 else second)
            legs(b,NAMED,(local_matrix(key)@parent)[3,:3],ankle,out,s,.28*pull)
        if n.startswith("upper"):
            start=(local_matrix(key)@parent)[3,:3]
            if grab:
                a,z=BELT[other]
                wrist=np.array([GAP-a-.077,56.5*scale(other)[1],s*z])
                adjustment=((-40.45,-42.8) if kind=="bounce" else
                            COUNTER[who-1] if who else REACH[other-1])
                wrist[0]+=.001*adjustment[int(s>0)]
                wrist+=np.array([.038,.14,.022*s])*toss
            else:
                wrist=np.array([.114,.816 if not who else .805,.25*s])
            reach(b,NAMED,start,wrist/body,out,np.array([-.35,-.26,.87*s]))
        if n.startswith("hand"):
            hand=np.eye(4)
            direction=[.98,.05,-.18*s] if grab else [.32,.92,-.16*s]
            hand[:3,:3]=h.bind()[n][:3,:3]@orientation(direction,Z)
            out[n]=hand
        if n in out:
            goal=quaternion(out[n][:3,:3]@parent[:3,:3].T/key["s"][0])
            leg=n.startswith(("thigh","shin","foot"))
            w=(1.-(smooth(f,16.,27.)-smooth(f,62.,79.)) if down else 1.) if leg else catch
            key["q"]=turn(np.asarray(key["q"]),goal,w)
        world[b["id"]]=local_matrix(key)@parent
        keys.append(key)
    return keys,{b["name"]:world[b["id"]] for b in PARTS}


@lru_cache(None)
def surfaces(who):
    # Precompute weighted bind vertices once. Only Y is needed to solve
    # a ground contact, so the same exact skinning runs over a whole bank.
    people=h.game_person((SCOUT,*FOES)[who])
    rest=h.bind()
    data=[]
    for part in people:
        if part["role"] not in ("body","outfit","face"):continue
        mesh=h.mesh(part["path"])[0]
        weights=mesh.weights()
        points=np.column_stack([mesh.points,np.ones(len(mesh.points))])
        entries=[]
        for j,name in enumerate(mesh.bones):
            mask=np.flatnonzero(weights[:,j]>0)
            if not len(mask) or name not in rest:continue
            local=points[mask]@np.linalg.inv(rest[name])
            entries.append((mask,name,local*weights[mask,j,None]))
        data.append((len(points),entries))
    return data


def lows(who,worlds):
    result=np.full(len(worlds),999.)
    for count,entries in surfaces(who):
        # Keep work buffers small with the high-resolution portrait meshes.
        for i in range(0,len(worlds),12):
            samples=worlds[i:i+12]
            y=np.zeros((count,len(samples)))
            for indices,name,verts in entries:
                col=np.array([m[name][:,1] for m in samples])
                y[indices]+=np.einsum("ik,jk->ij",verts,col)
            result[i:i+len(samples)]=np.minimum(result[i:i+len(samples)],y.min(0))
    return result


@lru_cache(None)
def motion(who,other,kind):
    rows,worlds=zip(*(pose(who,other,kind,i) for i in range(COUNT)))
    floor=lows(who,worlds)
    rows=list(rows)
    for f,row in enumerate(rows):
        clearance=.048
        if who in (1,3,4,7) and kind=="taker" and floor[f]<floor[0]-.001:
            # The long coat reaches the ground before the boots do. Extend
            # both knees below it without changing the grip or root.
            extra=floor[0]-floor[f]
            row=rows[f]=pose(who,other,kind,f,extra)[0]
        if kind=="fall":
            clearance+=4.7*(smooth(f,18.,25.)-smooth(f,25.,35.))
        row[0]["p"][1]+=clearance-floor[f]
    return rows


def build(folder):
    folder.mkdir(parents=True,exist_ok=True)
    def frames():
        for who,other,kind in layout():
            yield from motion(who,0 if kind=="fall" else other,kind)
    (folder/"quick_throw.mot").write_bytes(bank(PARTS,frames()))


if __name__=="__main__":build(Path(sys.argv[1]))
