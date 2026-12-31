"""Field-only bow on EP2610. Seated acting on the original Hiro and Yosai rigs."""
from pathlib import Path
import sys
import numpy as np

from desk_pose import desk_keys
from drop_soup_motion import smooth, local_matrix, matrix, quaternion
from foe_fidgets import motion_bytes
from human_fit import Mesh, motion, read
from kitsuki_hands import X, Y, Z, FINGERS, orientation
from quarry_motion import blend
from ushimo_motion import hands


def cat(base):
    # The battle skin weights the nearest paw to the jaw. Only this field
    # instance needs independent motion. Preserve topology and all UV seams.
    original = read("resource/native_foe/EP2610.mdl")
    body = Mesh(original)
    x,y,z = body.points.T
    def falloff(a):
        t = np.clip(a,0,1)
        return t*t*(3.-2.*t)
    amount = falloff((x-23)/16)*falloff((y-6)/12)
    weights = np.zeros((len(x),len(body.bones)))
    weights[:,body.bones.index("head")] = amount
    weights[:,body.bones.index("root")] = 1.-amount
    body.set_weights(weights)
    parts = motion("native_foe/EP2610")
    assert all(b["parent"]<0 for b in parts)
    tracks = [[] for b in parts]
    for f in range(71):
        bow = smooth(f,6,49)
        pitch = matrix(Z,-.445*bow)
        pivot = np.array([25.,25.,0.])
        for b,track in zip(parts,tracks):
            k = blend(b["keys"][0],b["keys"][0],0.)
            r = b["bind"][:3,:3].copy()
            k["s"] = np.sign(k["s"])*np.linalg.norm(r,axis=1)
            k["p"] = b["bind"][3,:3].copy()
            if b["name"] == "head":
                k["p"] = (k["p"]-pivot)@pitch+pivot
                r = r@pitch
            k["q"] = quaternion(r/k["s"][:,None])
            if track and track[-1]["q"]@k["q"]<0:k["q"]=-k["q"]
            track.append(k)
    shifted=body.points+amount[:,None]*((body.points-pivot)@pitch+pivot-body.points)
    assert np.array_equal(body.points[y<6],shifted[y<6])
    assert shifted[amount>.001,1].min()>0.
    assert all(np.array_equal(data,Mesh(original).stream[i]) for i,data in body.stream.items() if i not in (6,7))
    (base/"hush_tiger.mdl").write_bytes(body.data)
    (base/"hush_tiger.mot").write_bytes(motion_bytes(parts,tracks))


def bowl(f):
    rise = smooth(f,27,76)-smooth(f,113,162)
    tip = smooth(f,73,90)-smooth(f,99,116)
    return np.array([0.,.5295+.291*rise+.026*tip,.417-.205*rise]),-.67*tip


def act(parts,f,yosai,errors):
    scale=.01125*np.array([1.08,1.205,1.11] if yosai else [1.153,1.171,1.153])
    width=np.array([1.14,1.,1.14] if yosai else [1.,1.,1.])
    named={b["name"]:b for b in parts}
    goals,mat,wrists,palms={},{},{},{}
    rise=smooth(f,27,76)-smooth(f,113,162)
    scars=smooth(f,167,203)-smooth(f,278,318)
    lift=smooth(f,211,246) if yosai else smooth(f,270,315)
    for side,sign in [("N",1.),("F",-1.)]:
        if yosai:
            rot=orientation([.89,.05,-.48*sign],[0.,1.*sign,0.])
            p=np.array([sign*.088,.413,.235])
        else:
            cup,pitch=bowl(f)
            up=[.999,-.07,0.]
            rot=orientation(up,[0.,0.,1.])@matrix(Z,-pitch)
            p=cup+np.array([sign*.069,-.002,0.])
            # Empty hands to the bowl, then one hand raised to regard his arm.
            hold=smooth(f,0,23)-smooth(f,163,201)
            rest=np.array([sign*.134,.379,.24])
            if side=="N":
                rest+=scars*np.array([-.047,.242,.039])
                rot=rot@matrix(X,.98*scars)
            p=p*hold+rest*(1.-hold)
        palms[side]=rot
        wrists[side]=(np.array([p[2],p[1],-p[0]])/scale-np.array([0.,-5.,0.])@rot)/width
    keys=[]
    for b,k in desk_keys(parts,lift=7.):
        name=b["name"]
        parent=mat.get(b["parent"],np.eye(4))
        if name in ("spine","head"):
            nod=-.18 if name=="head" else -.048
            if yosai:
                nod+=.024*np.cos(f*.084)+.29*lift
            else:
                nod+=.25*rise+.27*lift-.101*scars
            axes=(local_matrix(k)@parent)[:3,:3]@matrix(Z,nod)
            k["q"]=quaternion(axes@np.linalg.inv(parent[:3,:3]))
        if name.startswith("foot"):
            k["q"]=quaternion(b["bind"][:3,:3]@matrix(Z,-1.976)@np.linalg.inv(parent[:3,:3]))
        if name.startswith("upper"):
            side=name[-1]
            shoulder=(local_matrix(k)@parent)[3,:3]
            hands(b,named,shoulder,wrists[side],goals)
        if name in goals:
            k["q"]=quaternion((goals[name]@np.linalg.inv(parent))[:3,:3])
        if name.startswith(("hand",)+FINGERS):
            side=name[-1] if name.startswith("hand") else name[-2]
            rot=palms[side]
            if name.startswith(FINGERS):
                curl=.12 if yosai else .212
                rot=matrix(X,(-1. if side=="N" else 1.)*curl*int(name[-1]))@rot
            k["q"]=quaternion(b["bind"][:3,:3]@rot@np.linalg.inv(parent[:3,:3]))
        mat[b["id"]]=local_matrix(k)@parent
        if name.startswith("hand"):
            errors.append((np.linalg.norm((mat[b["id"]][3,:3]-wrists[side])*scale*width), f, side))
        keys.append(k)
    return keys


def seated(base):
    parts=motion("native_chara/town")
    tracks=[[] for b in parts]
    for yosai,n in ((False,328),(True,261)):
        errors=[]
        for f in range(n):
            for track,k in zip(tracks,act(parts,f,yosai,errors)):
                if track and track[-1]["q"]@k["q"]<0:k["q"]=-k["q"]
                track.append(k)
        print("Yosai" if yosai else "Hiro", max(errors))
        assert max(errors)[0] < .002
    (base/"hush_palms.mot").write_bytes(motion_bytes(parts,tracks))


if __name__=="__main__":
    root=Path(sys.argv[1])/"resource/native_environment"
    root.mkdir(parents=True,exist_ok=True)
    cat(root)
    seated(root)
