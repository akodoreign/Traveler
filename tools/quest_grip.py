"""Fit scripted contacts from neutral bind joints. Run with --output DIR to stage motions."""
from functools import lru_cache
from math import asin, atan2, cos, sin, radians
from pathlib import Path
import numpy as np
from drop_soup_motion import matrix, unit, local_matrix
from kitsuki_hands import X, Y, Z, FINGERS

# Unlike weapon clips, these props have their own scene transforms. Work in
# the actor's local metres, then solve the arm in native town rig units.
def handle(target, axis, scale, side, radius, reach=X):
    up = unit(np.asarray(axis) / scale)
    forward = unit(reach - up * (up @ reach))
    turn = np.array([up, -forward, np.cross(up, -forward)])
    thickness = radius / np.linalg.norm(turn[2] * scale)
    centre = np.array([0., -4.86, (1 if side == 'N' else -1) * (.53 + thickness)])
    return target / scale - centre @ turn, turn, thickness


@lru_cache(None)
def skeleton():
    from valley_hands import rig
    return {b['name']: b['bind'][3, :3] for b in rig('native_chara/town')}


# Free hand angles from grip_motion.cpp. Each joint aims tangentially
# around the cylinder, allowing for the pad on the inside of the finger.
REST = ((16,22,12), (19,27,15), (24,32,18), (29,36,20))


@lru_cache(64)
def wrap(side, thickness):
    inward = 1 if side == 'N' else -1
    bones = skeleton()
    angles = {}
    for i, finger in enumerate(FINGERS[1:]):
        base = finger + side
        p = bones[base+'1'] - bones['hand'+side]
        forward, depth = -p[1], inward*p[2]
        previous = 0.
        for j in range(1, 4):
            key = base+str(j)
            diff = bones[base+str(j+1)]-bones[key] if j < 3 else -Y
            a, b = 4.86-forward, .53+thickness-depth
            tangent = atan2(b,a) - asin(min(1., (thickness+.43)/np.hypot(a,b)))
            rest = atan2(inward*diff[2], -diff[1])
            bend = np.clip(tangent-rest, previous, previous+radians((75,95,70)[j-1]))
            angles[key] = (radians(sum(REST[i][:j])), bend)
            previous = bend
            length = np.hypot(diff[1],diff[2])
            forward += cos(bend+rest)*length
            depth += sin(bend+rest)*length
    return angles


def finger_turn(name, turn, thickness, strength):
    if name.startswith('hand'):
        return turn
    side = name[-2]
    sign = -1 if side == 'N' else 1
    if name.startswith('thumb'):
        # Oppose the thumb over the index instead of curling it with the fingers.
        distal = name[-1]=='2'
        bend = radians((10 if distal else 6) + strength*(25 if distal else 18))
        oppose = radians((12 if distal else 6) + strength*(41 if distal else 26))
        return matrix(X,sign*bend) @ matrix(Z,-oppose) @ turn
    free, closed = wrap(side,thickness)[name]
    return matrix(X, sign*(free + strength*(closed-free))) @ turn


def desk_turn(name, turn):
    if name.startswith('hand'):
        return turn
    curl = .092 if name.startswith(('ring','little')) else .067 if name.startswith('thumb') else .048
    return matrix(X, (-1 if name[-2]=='N' else 1)*curl*int(name[-1])) @ turn


@lru_cache(128)
def pad(side, rotation):
    """Lowest pad of the open hand including the unrigged fingertip."""
    turn = np.reshape(rotation, (3,3))
    bones = skeleton()
    low = 0.
    for finger in FINGERS:
        key = finger+side+'1'
        p = (bones[key]-bones['hand'+side]) @ turn
        for j in range(1, 3 if finger=='thumb' else 4):
            key = finger+side+str(j)
            nxt = bones.get(finger+side+str(j+1))
            segment = nxt-bones[key] if nxt is not None else -Y*(.92 if finger=='little' else 1.12)
            p = p + segment @ desk_turn(key,turn)
            low = min(low, p[1])
    return low-.40


def desk(target, scale, side, turn):
    # target is the middle fingertip's horizontal position and the contact
    # plane height, including any deliberate lift during a release.
    root = target/scale - np.array([.51,-9.02,-.4 if side=='N' else .4]) @ turn
    root[1] = target[1]/scale[1] - pad(side,tuple(turn.ravel()))
    return root, turn

# Registered scene guides only. Other interactions (notably sword hilts,
# cups and brush tips) must supply their own prop trajectories first.
GUIDES = {
    "truce_fan":"truce_sign", "ford_signal":"ford_arrow", "ford_wade":"ford_wade",
    "ford_brace":"ford_logs", "bank_evidence":"riverside_lamp", "report_twice":"seal_report",
}


def frames(parts):
    for f in range(len(parts[0]['keys'])):
        world, named = {}, {}
        for b in parts:
            m = local_matrix(b['keys'][f]) @ world.get(b['parent'], np.eye(4))
            world[b['id']] = named[b['name']] = m
        yield f, named


def targets(name, i):
    import truce_sign as fan, ford_logs as spear, ford_wade as walk
    import riverside_lamp as lamp, seal_report as report
    from drop_soup_motion import smooth
    scale = fan.SCALE*[1.045,1.,1.045]
    if name=='truce_fan' and i<360:
        host = i>=180
        yield ('F' if host else 'N'), fan.grasp(i%180,host)[0], fan.CHIEF if host else scale
    elif name=='ford_brace':
        aim=spear.TIP+1.484*spear.D+[.161*smooth(i,9.,54.),0.,0.]
        yield 'N',handle(aim,spear.D,spear.SCALE,'N',spear.R)[0],spear.SCALE
    elif name=='ford_signal':
        t=smooth(i,9.,69.)
        yield 'N',fan.grasp(179,False)[0]+np.array([-.045*t+.097*sin(np.pi*t),.343*t,-.062*t])/scale,scale
    elif name=='ford_wade':
        w=sin(np.pi*i/walk.FRAMES)
        yield 'N',fan.grasp(179,False)[0]+np.array([0.,-.04834+.01449*w*w,-.01139*w])/scale,scale
    elif name=='bank_evidence':
        for s in 'NF':
            yield s,lamp.wrist(i%196,s,i>=196)[0],lamp.RIG
    elif name=='report_twice':
        for s in 'NF':
            yield s,report.wrist(i,s)[0],report.SCALE


def audit(name, parts):
    worst = (0.,0,'')
    for i, world in frames(parts):
        for side,goal,scale in targets(name,i):
            error = np.linalg.norm((world['hand'+side][3,:3]-goal)*scale)
            if not np.isfinite(error):
                raise ValueError((name,i,side))
            worst = max(worst,(error,i,side))
    if not worst[2]:
        raise ValueError('No grip samples for '+name)
    return worst


def main():
    import argparse, importlib, tempfile
    from motfile import load
    from valley_hands import rig
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,help='empty staging directory for the corrected resource tree')
    parser.add_argument('names',nargs='*',help=', '.join(GUIDES))
    args=parser.parse_args()
    pending={}
    for name in args.names or GUIDES:
        if name not in GUIDES:
            parser.error('No contact guide for '+name)
        old=rig('native_environment/'+name)
        before=audit(name,old)
        data=importlib.import_module(GUIDES[name]).motion()
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/(name+'.mot')
            f.write_bytes(data)
            new=load(f)['parts']
        def structure(parts):
            return [(b['name'],b['id'],b['parent'],len(b['keys'])) for b in parts]
        if structure(old)!=structure(new):
            raise ValueError('Changed rig or clip length for '+name)
        error,i,side=audit(name,new)
        print(f'{name} max wrist error {before[0]*1000:.2f} -> {error*1000:.2f} mm, frame {i} {side}',flush=True)
        pending[name]=(error,data)
    if any(e>.002 for e,_ in pending.values()):
        raise SystemExit('Unreachable contact. No files written.')
    if args.output:
        dest=args.output/'resource/native_environment'
        dest.mkdir(parents=True,exist_ok=False)
        for name,(_,data) in pending.items():
            (dest/(name+'.mot')).write_bytes(data)


if __name__=='__main__':
    main()
