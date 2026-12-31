"""Audit human scene motions and improve elbow placement without moving held objects."""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import tempfile
import zlib

import numpy as np
from motfile import load
from human_fit import PROJECT
from quest_grip import GUIDES, audit

PREFIX = "resource/native_environment/"


def dot(a,b):
    return np.sum(a*b,axis=-1)


def length(v):
    return np.linalg.norm(v,axis=-1)


def normalize(v):
    return v/np.maximum(length(v)[:,None],1e-10)


def matrices(b):
    keys=b['keys']
    q=np.array([k['q'] for k in keys])
    w,x,y,z=normalize(q).T
    m=np.empty((len(q),4,4))
    m[:,:,:3]=np.stack((1-2*(y*y+z*z),2*(x*y+w*z),2*(x*z-w*y),
                          2*(x*y-w*z),1-2*(x*x+z*z),2*(y*z+w*x),
                          2*(x*z+w*y),2*(y*z-w*x),1-2*(x*x+y*y),
                          *np.array([k['p'] for k in keys]).T),axis=1).reshape(-1,4,3)
    m[:,:3,:3]*=np.array([k['s'] for k in keys])[:,:,None]
    m[:,:,3]=[0.,0.,0.,1.]
    return m


def world(parts):
    by_id={}
    for b in parts:
        by_id[b['id']]=matrices(b) @ by_id.get(b['parent'],np.eye(4))
    return {b['name']:by_id[b['id']] for b in parts}


def arm(w,named,s):
    upper,fore,hand=[w[k+s] for k in ('upper','fore','hand')]
    a,b,c=[m[:,3,:3] for m in (upper,fore,hand)]
    palm=normalize(-np.linalg.inv(named['hand'+s]['bind'][:3,:3])[1] @ hand[:,:3,:3])
    return a,b,c,palm


def angles(w,named,s):
    a,b,c,palm=arm(w,named,s)
    return np.degrees(np.arccos(np.clip(dot(normalize(c-b),palm),-1.,1.)))


def scan():
    index=json.loads((PROJECT/'rtpacks/active.json').read_bytes())
    folder=PROJECT/'rtpacks'/index['generation']
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'scan.mot'
        for key,(shard,offset,size,*_) in sorted(index['entries'].items()):
            if not (key.startswith(PREFIX) and key.endswith('.mot')):
                continue
            with (folder/shard).open('rb') as f:
                f.seek(offset)
                data=zlib.decompress(f.read(size))
            path.write_bytes(data)
            yield key[len(PREFIX):-4],load(path),data


# For unknown grips keep the ENTIRE hand transform. The optional offsets
# below are the authored local contact points used by those generators.
PADS={'riverside_kneel','sleet_read','sleet_kneel',
      'harbour_hand','office_pass','twice_sealed','letter_close'}


def anchor(name,s):
    if name in PADS:
        return np.array([.81,-7.31,.149 if s=='F' else -.149])
    if name=='lion_go_hand' and s=='N':
        return np.array([.81,-8.05,-.149])
    return np.zeros(3)


def rotate(axis,t):
    x,y,z=normalize(axis).T
    c=np.cos(t); g=1-c; h=np.sin(t)
    return np.stack((c+g*x*x,g*x*y+h*z,g*x*z-h*y,
                     g*x*y-h*z,c+g*y*y,g*y*z+h*x,
                     g*x*z+h*y,g*y*z-h*x,c+g*z*z),axis=1).reshape(-1,3,3)


def apply(v,m):
    return np.einsum('ni,nij->nj',v,m)


def shortest(a,b):
    u=normalize(a); v=normalize(b)
    cross=np.cross(u,v)
    return rotate(cross,np.arctan2(length(cross),dot(u,v)))


def soften(x):
    # No averaging across opposite turns or from a correction into a
    # neutral pose. Suppress short-lived pole flips at full extension.
    filt=np.convolve(np.pad(x,2,mode='edge'),[.1,.2,.4,.2,.1],mode='valid')
    return np.clip(filt,np.minimum(x,0.),np.maximum(x,0.))


def solve(a,b,c,palm,contact,side,attenuation=1.):
    axis=normalize(c-a)
    l1=length(b-a)
    l2=length(c-b)
    flex=np.degrees(np.arccos(np.clip(dot(normalize(c-b),palm),-1.,1.)))
    # Swivel the elbow around shoulder-to-wrist. Both segment lengths
    # are invariant. Limit elbow travel to five native units.
    radial=b-a-dot(b-a,axis)[:,None]*axis
    sine=dot(np.cross(-normalize(radial),palm),axis)
    weight=np.clip((flex-48.)/25.,0.,1.)
    limit=np.minimum(.73,5./np.maximum(length(radial),.01))
    turn=soften(limit*np.tanh(3.*sine)*weight)*attenuation
    elbow=a+apply(b-a,rotate(axis,turn))
    # Rotate a known contact around its pin, then reconstruct the elbow
    # from the two arm lengths. No finger pin is inferred from proximity.
    wrist=c.copy()
    hand=np.broadcast_to(np.eye(3),(len(a),3,3)).copy()
    if np.any(contact):
        for _ in range(3):
            fore=normalize(wrist-elbow)
            direction=apply(palm,hand)
            bend=np.arccos(np.clip(dot(fore,direction),-1.,1.))
            amount=soften(np.clip((bend-.87)*.42,0.,.135))*attenuation
            candidate=hand @ rotate(np.cross(direction,fore),amount)
            pos=c+contact-apply(contact,candidate)
            dist=length(pos-a)
            line=normalize(pos-a)
            along=(l1*l1-l2*l2+dist*dist)/(2*np.maximum(.01,dist))
            pole=normalize(elbow-a-dot(elbow-a,line)[:,None]*line)
            new=a+line*along[:,None]+pole*np.sqrt(np.maximum(0.,l1*l1-along*along))[:,None]
            valid=(dist<l1+l2-.025)&(dist>np.abs(l1-l2)+.2)&(length(new-b)<5.5)
            valid&=dot(normalize(pos-new),apply(palm,candidate))>np.cos(bend)
            hand[valid]=candidate[valid]
            elbow[valid]=new[valid]
            wrist[valid]=pos[valid]
    # Keep elbows on their own side and avoid newly intersecting the trunk.
    sign=1 if side=='F' else -1
    valid=(elbow[:,2]*sign>=np.minimum(b[:,2]*sign,9.)-.01)
    valid&=(dot(normalize(wrist-elbow),apply(palm,hand))>dot(normalize(c-b),palm)+.001)
    elbow[~valid]=b[~valid]; wrist[~valid]=c[~valid]; hand[~valid]=np.eye(3)
    return shortest(b-a,elbow-a),shortest(c-b,wrist-elbow),hand,valid


def correct(name,parts,w,stats):
    from drop_soup_motion import quaternion
    from foe_fidgets import motion_bytes
    named={b['name']:b for b in parts}
    byid={b['id']:b for b in parts}
    changed=False
    for s in 'NF':
        v=angles(w,named,s)
        stats[s]=[round(float(v.max()),1),int((v>65).sum()),int(v.argmax())]
        if v.max()<=65:
            continue
        keys=['upper'+s,'fore'+s,'hand'+s]
        if any(byid[named[k]['parent']]['name']!=prev for k,prev in zip(keys[1:],keys)):
            continue
        a,b,c,palm=arm(w,named,s)
        offset=anchor(name,s) @ np.linalg.inv(named[keys[-1]]['bind'][:3,:3]) @ w[keys[-1]][:,:3,:3]
        # Limit added elbow/wrist velocity. Re-solve the chain at lower
        # weight on either side of a pole change, never blend joint positions.
        ramp=np.ones(len(a))
        for _ in range(10):
            u,f,h,valid=solve(a,b,c,palm,offset,s,ramp)
            moves=(apply(b-a,u)-(b-a),offset-apply(offset,h))
            jumps=np.maximum(*(length(np.diff(x,axis=0)) for x in moves))
            jumps[length(np.diff(a,axis=0))>4.]=0.  # separate clips in one file
            if jumps.max(initial=0.)<1.35:
                break
            large=np.maximum(np.r_[0.,jumps],np.r_[jumps,0.])
            for shift in range(1,5):
                large=np.maximum(large,np.maximum(np.r_[0.,large[:-1]],np.r_[large[1:],0.])*.78)
            ramp*=np.clip(1.18/np.maximum(large,.01),.45,1.)
        else:
            stats['hold'+s]='abrupt pole change'
            continue
        if not valid.any():
            continue
        parent=w[byid[named[keys[0]]['parent']]['name']][:,:3,:3]
        for k,r in zip(keys,(u,f,h)):
            target=w[k][:,:3,:3] @ r
            local=target @ np.linalg.inv(parent)
            for j in np.flatnonzero(valid):
                key=named[k]['keys'][j]
                q=quaternion(local[j]/np.array(key['s'])[:,None])
                key['q']=q if q@key['q']>=0 else -q
            parent=target
        changed=True
    return motion_bytes(parts,[b['keys'] for b in parts]) if changed else None


def validate(name,parts,w,row):
    after=world(parts)
    named={b['name']:b for b in parts}
    for side in 'NF':
        k='hand'+side
        def pin(state):
            return (anchor(name,side) @ np.linalg.inv(named[k]['bind'][:3,:3])
                    @ state[k][:,:3,:3] + state[k][:,3,:3])
        drift=length(pin(after)-pin(w))
        if drift.max()>.12:
            raise ValueError((name,side,'pin displacement',drift.max()))
        for joint in ['fore'+side,k]:
            delta=after[joint][:,3,:3]-w[joint][:,3,:3]
            if len(delta)>1:
                row['jump']=max(row.get('jump',0.),round(float(length(np.diff(delta,axis=0)).max()),2))
        bend=angles(after,named,side)
        if (bend-angles(w,named,side)).max()>.25:
            raise ValueError((name,side,'worse wrist bend'))
        row[side]+=[round(float(bend.max()),1),int((bend>65).sum()),round(float(drift.max()),4)]


REBUILD={**GUIDES,'mountain_tea':'two_cups','court_jade_mountain':'mountain_poses','lion_go_hand':'lion_reach','harbour_hand':'harbour_hands'}
CATALOG=Path(__file__).with_name('scene_arm_sources.json')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',required=True,type=Path)
    parser.add_argument('--output',type=Path,help='new empty folder for reviewed corrections')
    args=parser.parse_args()
    report={}; changes={}
    catalog=json.loads(CATALOG.read_text()) if CATALOG.is_file() else {}
    proposed={}
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'check.mot'
        for name,motion,data in scan():
            original=digest(data)
            record=catalog.get(name)
            if name in REBUILD and (not record or original==record['source']):
                data=importlib.import_module(REBUILD[name]).motion()
                path.write_bytes(data)
                motion=load(path)
            parts=motion['parts']
            named={b['name']:b for b in parts}
            row=report[name]={}
            if not all(k+s in named for k in ('upper','fore','hand') for s in 'NF'):
                row['skip']='no pair of arms'
                continue
            if len({(b['start'],b['end']) for b in parts})!=1 or parts[0]['start']!=0 or motion['customs']:
                row['skip']='custom timing'
                continue
            w=world(parts)
            row['frames']=len(w['handN'])
            # Never stack corrections on exported motion. A new unreviewed
            # revision is measured only until its source hash is enrolled.
            if record and original!=record['source']:
                row['status']='already fitted' if original==record['result'] else 'changed source, review'
                for side in 'NF':
                    v=angles(w,named,side)
                    row[side]=[round(float(v.max()),1),int((v>65).sum()),int(v.argmax())]
                continue
            result=correct(name,parts,w,row)
            if result:
                path.write_bytes(result)
                validate(name,load(path)['parts'],w,row)
            final=result or data
            if name in GUIDES:
                path.write_bytes(final)
                if audit(name,load(path)['parts'])[0] > .002:
                    raise ValueError('Unreachable grip for '+name)
            if digest(final)!=original:
                proposed[name]=dict(source=original,result=digest(final))
                changes[name]=final
    args.report.write_text(json.dumps(report,indent=1))
    print(len(report),'motions',sum('frames' in r for r in report.values()),'human',len(changes),'changed')
    args.report.with_suffix('.sources.json').write_text(json.dumps(proposed,indent=2,sort_keys=True)+'\n')
    if args.output:
        if not changes:
            return
        if any(catalog.get(k)!=v for k,v in proposed.items()):
            raise SystemExit('Review the proposed source and result hashes before exporting.')
        dest=args.output/PREFIX
        dest.mkdir(parents=True,exist_ok=False)
        for name,data in changes.items():
            (dest/(name+'.mot')).write_bytes(data)


if __name__=='__main__':
    main()
