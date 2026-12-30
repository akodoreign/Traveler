"""Roll the wet pearl over Sayo's fingers, then lift it in her right hand.
The table is fitted against the exact per-frame skinned palm and nail vertices.
No change to the roadside hermit's shared movements or field hand mesh.
"""
from pathlib import Path
import json,math
import numpy as np
import human_fit as h
from drop_soup_motion import local_matrix,matrix,quaternion,smooth,unit
from foe_fidgets import motion_bytes
from hoshi_roofs import write
from quarry_motion import blend
from ushimo_motion import hands

X,Y,Z,TURN=50.12,2.081055,18.43,-.324
ORIGIN=np.array([50.109,2.1331,18.838])
FRAMES=137

def build_track():
    parts=h.motion("native_chara/town")
    sizes=.01125*np.array(json.loads(h.read("resource/native_chara/roster.json"))["trav_sayo"]["proportions"])
    named={b["name"]:b for b in parts}
    model=h.Mesh(h.read("resource/native_human/shared_female.mdl"))
    ids=[i for i,name in enumerate(model.bones) if name in ("handN","foreN")or any(name.startswith(p)for p in("ringN","littleN","indexN","thumbN","middleN"))]
    picked=model.weights()[:,ids].sum(1)>.95
    pos=np.column_stack([model.points[picked],np.ones(picked.sum())])
    weights=model.weights()[picked][:,ids]
    inv=np.array([np.linalg.inv(named[model.bones[i]]["bind"])for i in ids])
    base={}
    for b in parts:
        base[b["id"]]=local_matrix(b["keys"][2360])@base.get(b["parent"],np.eye(4))
    bones={b["name"]:base[b["id"]]for b in parts}
    u=unit(bones["middleN1"][3,:3]-bones["handN"][3,:3])
    v=bones["indexN1"][3,:3]-bones["littleN1"][3,:3]
    v=unit(v-u*(u@v))
    plane=np.array([u,v,np.cross(u,v)])
    palm=bones["handN"][:3,:3]@plane.T@np.array([[1.,0.,0.],[0.,0.,-1.],[0.,1.,0.]])
    hand=np.array([math.sin(TURN),0.,math.cos(TURN)])
    thumb=np.array([-math.cos(TURN),0.,math.sin(TURN)])
    local=np.array([hand,[0.,1.,0.],thumb])
    anchor=np.array([X,Y,Z])
    start=local@(ORIGIN-anchor)
    rows=[[]for b in parts]
    centers=[]
    fit=[]
    for frame in range(FRAMES):
        reach=smooth(frame,0,38)
        roll=smooth(frame,40,63)
        lift=smooth(frame,60,92)
        bow=smooth(frame,94,115)-smooth(frame,115,136)
        lean=.18+.885*reach-.905*lift+.16*bow
        tip=-.155+.104*lift
        desired=np.array([start[0]-.147+.116*roll,.026,start[2]-.012])
        wrist=(1.-reach)*np.array([.219,.278,-.111])+reach*desired
        wrist[1]+=.074*math.sin(math.pi*reach)
        wrist=wrist*(1.-lift)+lift*np.array([.245+.028*bow,.317-.022*bow,-.084])
        out={};world={}
        for j,b in enumerate(parts):
            parent=world.get(b["parent"],np.eye(4))
            name=b["name"]
            src=b["keys"][2360]
            key=blend(src,src,0.)
            full=local_matrix(key)@parent
            if name in ("spine","head"):
                delta=-lean if name=="spine"else lean*.534-.167*bow
                rot=full[:3,:3]@matrix(np.array([0.,0.,1.]),delta)
                key["q"]=quaternion(rot@np.linalg.inv(parent[:3,:3])/np.array(key["s"])[:,None])
            if name.startswith("upper"):
                target=np.array([13.+12.*reach*(1.-lift),22.-6.*reach*(1.-lift),13.])if name[-1]=="F"else wrist/sizes
                hands(b,named,full[3,:3],target,out)
            if name in out:key["q"]=quaternion((out[name]@np.linalg.inv(parent))[:3,:3])
            if name=="handN":
                key["q"]=quaternion(palm@matrix(np.array([0.,0.,1.]),tip)@np.linalg.inv(parent[:3,:3])/np.array(key["s"])[:,None])
            if rows[j]and rows[j][-1]["q"]@key["q"]<0:key["q"]=-key["q"]
            world[b["id"]]=local_matrix(key)@parent
            rows[j].append(key)
        here={b["name"]:world[b["id"]]for b in parts}
        actual=here["handN"][3,:3]*sizes
        skin=np.array([here[model.bones[i]]for i in ids])
        surface=np.einsum('pi,ijq,pj->pq',weights,inv@skin,pos)[:,:3]*sizes
        center=(1.-lift)*start+lift*(actual+np.array([.031,0.,.012]))
        dist=(surface[:,0]-center[0])**2+(surface[:,2]-center[2])**2
        touched=dist<.05**2
        y=max(.052045,np.max(surface[touched,1]+np.sqrt(.05**2-dist[touched])*1.038,initial=0.))
        center[1]=y
        delta=surface-center
        delta[:,1]/=1.038
        nearest=np.linalg.norm(delta,axis=1).min()-.05
        centers.append((anchor+center@local).round(6).tolist())
        fit.append((frame,surface[:,1].min(),nearest,np.linalg.norm(actual-wrist),*actual,*center))
    return parts,rows,np.array(centers),np.array(fit)

def table(centers):
    return 'local jewel=['+',\n'.join(json.dumps(v,separators=(',',':'))for v in centers.tolist())+'];'

def build(root):
    parts,rows,centers,fit=build_track()
    assert np.max(fit[:,3])<.0007
    assert np.min(fit[:,1])>.012
    assert np.max(np.abs(fit[44:,2]))<.00001
    assert np.allclose(centers[:44],ORIGIN,rtol=0.,atol=1e-5)
    write(root/"brood_sayo.mot",motion_bytes(parts,rows))
    return centers,fit
