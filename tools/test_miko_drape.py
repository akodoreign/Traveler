"""Inspect both free Miko hems against the production 60 Hz banks, including rapid turns."""
import human_fit as h
import numpy as np
from scipy.spatial.transform import Rotation

def frames(mode):
    world, names = {}, {}
    tracks = h.motion('native_chara/natsuko_miko_' + mode)
    n = 1 + max(t['end'] for t in tracks)
    for part in tracks:
        keys = part['keys']
        q = np.asarray([k['q'] for k in keys])
        local = np.broadcast_to(np.eye(4), (len(keys), 4, 4)).copy()
        local[:, :3, :3] = Rotation.from_quat(q[:, [1,2,3,0]]).as_matrix().transpose(0,2,1)
        local[:, :3, :3] *= np.asarray([k['s'] for k in keys])[:, :, None]
        local[:, 3, :3] = [k['p'] for k in keys]
        m = local[np.clip(np.arange(n) - part['start'], 0, len(keys)-1)]
        if part['parent'] >= 0:
            m = m @ world[part['parent']]
        names[part['name']] = world[part['id']] = m
    return names


def verify(mode):
    outfit = h.game_person('trav_natsuko', {'body':'A209'})[1]
    m, _ = h.mesh(outfit['path'])
    assert m.bones[31:] == ['foreF', 'upperF', 'foreN', 'upperN']
    assert np.all(m.stream[h.WEIGHT].astype(int).sum(1) == 255)
    w, rest, world = m.weights(), h.bind(), frames(mode)
    p = m.points
    for side, slot in [('F',31), ('N',33)]:
        # Opposite arms never share free-hem weights.
        d = w[:,slot:slot+2].sum(1)
        ids = np.where(d > .05)[0]
        assert len(ids)>1000 and np.all(p[ids,2] * (1 if side=='F' else -1) > 6)
        hem = np.argsort(d)[-32:]
        assert np.min(d[hem])>.7
        fore, hand = 'fore'+side, 'hand'+side
        a = np.linalg.inv(rest[fore]) @ world[fore]
        # At the deepest edge skinning is exclusively on the forearm pair.
        assert np.allclose(w[hem,m.bones.index(fore)] + w[hem,slot], 1)
        down = np.array([0., -24., 0.])
        q = np.c_[p[hem],np.ones(len(hem))] @ a
        q = q[:,:,:3] + (down - down @ a[:,:3,:3])[:,None,:] * d[hem,None]
        wrist = world[hand][:,3,:3]
        gap = wrist[:,None,1]-q[:,:,1]
        dist = np.linalg.norm(q - wrist[:,None],axis=-1)
        print(mode,side,len(a),'frames, vertical drop',np.round([gap.min(),gap.max()],2),
              'wrist distance',np.round([dist.min(),dist.max()],2))
        assert np.isfinite(q).all() and gap.min()>6 and dist.max()<36
        assert np.allclose(world[hand][len(a)//2], h.frame('native_chara/natsuko_miko_'+mode,len(a)//2)[hand])

if __name__=='__main__':
    for difficulty in ('easy','hard'):
        verify(difficulty)