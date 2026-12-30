"""One field-only jaw pose. The points, materials, bind and shared beetle are untouched."""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from court_frames import PROJECT
from drop_soup_motion import matrix,quaternion,smooth
from foe_fidgets import motion_bytes
from human_fit import Mesh,read
from motfile import load
from quarry_motion import blend

SOURCE='resource/native_foe/EP2690'
TRACKS=('root','head','leg1_0','leg-1_0')
X,Y,Z=np.eye(3)
NECK=np.array([5.,16.,0.])
COUNT=126


def ramp(x,a,b):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)


def weight(pts):
    x,y,z=pts.T
    # Preserve a single stationary root on the planted feet. The two joints
    # called leg1_0 and leg-1_0 are the existing mandible hinges in this rig.
    neck=ramp(x,-9.,16.)*(1.-ramp(abs(z),10.,26.5))
    tip=ramp(x,10.,24.)*ramp(abs(z),0.,6.)*(1.-ramp(abs(z),18.,26.))*ramp(x+y*.45,22.,26.)
    neck=np.maximum(neck,tip)
    w=np.column_stack((1.-neck,neck-tip,tip*(z<0.),tip*(z>=0.)))
    # Round cumulative weights to conserve all 255 units at UV seams.
    packed=np.rint(np.cumsum(w,axis=1)*255.)
    return np.diff(packed,axis=1,prepend=0.).astype('u1')


def skin():
    m=Mesh(read(SOURCE+'.mdl'))
    assert len(m.points)==36763 and len(m.faces[0])==60908
    slots=np.array([m.bones.index(k)for k in TRACKS])
    w=weight(m.points)
    order=np.argsort(-w.astype(int),kind='stable',axis=1)
    m.stream[6][:]=slots[order]
    m.stream[7][:]=np.take_along_axis(w,order,axis=1)
    out=bytes(m.data)
    a,b=Mesh(out),Mesh(read(SOURCE+'.mdl'))
    assert a.bones==b.bones and np.array_equal(a.faces[0],b.faces[0])
    assert all(np.array_equal(a.stream[i],b.stream[i])for i in a.stream if i not in (6,7))
    assert (a.stream[7].sum(axis=1)==255).all() and a.stream[6].max()<len(a.bones)
    return out


def lift(f,side):
    up=smooth(f,0,55)
    snap=smooth(f,43,55)
    rear=smooth(f,54,102)
    settle=smooth(f,105,125)
    tilt=matrix(Z,.292*(up+.24*rear-.077*settle))
    if not side:return tilt,NECK-NECK@tilt
    hinge=np.array([16.,16.,11.5*side])
    pitch=.19*(up-.122*rear+.071*settle)
    jaw=-.157*(1.-snap)+.292*snap-.034*settle
    turn=matrix(Z,pitch)@matrix(Y,side*jaw)
    # The mandibles are asymmetric. Let the points meet, then part with
    # the final lift. The correction is less than 6 mm per hinge.
    close=snap*(1.-settle)
    offset=np.array([.1285*side,-.086*side,.064 if side<0 else -.008])*close
    return turn@tilt,(hinge-hinge@turn-NECK)@tilt+NECK+offset


def motion():
    with TemporaryDirectory() as td:
        path=Path(td)/'source.mot'
        path.write_bytes(read(SOURCE+'.mot'))
        parts=load(path)['parts']
    assert all(b['parent']==-1 for b in parts)
    tracks=[[]for _ in parts]
    for f in range(COUNT):
        for b,t in zip(parts,tracks):
            k=blend(b['keys'][0],b['keys'][0],0.)
            r=b['bind'][:3,:3].copy()
            k['s']=np.sign(k['s'])*np.linalg.norm(r,axis=1)
            k['p']=b['bind'][3,:3].copy()
            if b['name'] in TRACKS[1:]:
                turn,off=lift(f,{'head':0,'leg1_0':-1,'leg-1_0':1}[b['name']])
                k['p']=k['p']@turn+off
                r=r@turn
            k['q']=quaternion(r/k['s'][:,None])
            if t and t[-1]['q']@k['q']<0:k['q']=-k['q']
            t.append(k)
    return motion_bytes(parts,tracks)


def files():
    return ['pitch_hinges.mdl','pitch_hinges.mot']


def build(root):
    (root/files()[0]).write_bytes(skin())
    (root/files()[1]).write_bytes(motion())


if __name__=='__main__':
    build(PROJECT/'resource/native_environment')
