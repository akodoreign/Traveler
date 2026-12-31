"""Rebuild EP198's combat, encounter and ready tracks from its eight bind axes.

python -B tools/orochi_heads.py STAGING_ROOT
Feed the mesh and both resource/native_foe motions to rt_packs as an overlay.
"""
import argparse
import math
from pathlib import Path
import struct

from foe_fidgets import motion_bytes, product, rotation
from human_fit import motion

FINE = 8
IDLE = 425
BOW = 506
END = 546
FOE = "native_foe/EP198"


def ease(t):
    t = min(1., max(0., t))
    return t*t*(3.-2.*t)


def nod(t):
    return math.sin(math.pi*t)**2


def angles(name, f, ready=False):
    """Pitch toward +X, turn, lean outward. Opposite heads lead different beats."""
    side, row = map(int, name[4:].split('_'))
    outward = -side
    index = row*2 + (side == 1)
    phase = (0., 2.6, 4.7, 1.3, 2.0, 5.5, 3.4, .6)[index]
    if ready and f < 155:
        cue, frame = divmod(f, 31)
        strength = nod(frame/30)
        watch = math.cos(phase + cue*1.7)
        return (strength*(5.*watch-3.), strength*7.*watch, outward*strength*2.)
    if ready or IDLE <= f < BOW:
        u = (f-155)/96 if ready else (f-IDLE)/80
        t = math.tau*u
        # Slow staggered sways. Ease into the neutral rail pose at either seam.
        envelope = nod(u)
        pitch = 5.*(math.sin(t+phase)-math.sin(phase)) - 2.5*envelope
        turn = 7.*math.sin(t+phase)*envelope
        lean = 2.*math.sin(t*2+phase)*envelope
        return pitch, turn, lean
    if f >= BOW:
        u = (f-BOW)/(END-BOW)
        if index == 0:
            return -41.*ease(u) + 2.*nod(u*2) * (1.-u), 0., 0.
        follow = ease((u-.04*row)/.85)
        return -follow*(8.-row), outward*4.*follow, outward*2.*follow
    frame = f/FINE
    if 23 <= frame <= 29:
        u = (frame-23)/6
        # A short wind-up, a leading pair of snapping jaws and a rippling recovery.
        strike = ease((u-.16-.027*index)/.30)*(1.-ease((u-.56-.016*index)/.32))
        return 7.*nod(u)-strike*(36.-row*4.), outward*strike*3., outward*nod(u)*2.
    if 31 <= frame <= 36:
        u = (frame-31)/5
        return (10.-row)*math.sin(math.tau*u)*nod(u), outward*nod(u)*6., outward*nod(u)*3.
    if 38 <= frame <= 41:
        u = (frame-38)/3
        return (12.-row)*nod(u), 5.*nod(u)*math.sin(phase), 0.
    if 43 <= frame <= 45:
        return -(9.-row)*nod((frame-43)/2), 0., 0.
    if 47 <= frame < IDLE/FINE:
        return -(38.-row*4.)*ease((frame-47-.08*index)/4.4), 0., 0.
    if 0 <= frame <= 8 or 13 <= frame <= 21:
        u = (frame if frame <= 8 else frame-13)/8
        return 4.*math.sin(math.tau*u+phase)*nod(u), 0., outward*nod(u)
    return 0., 0., 0.


def generate(parts, ready=False):
    expected = {'root'} | {f'neck{s}_{r}' for s in (-1, 1) for r in range(4)}
    if {p['name'] for p in parts} != expected or len(parts) != 9:
        raise ValueError("EP198 must have one fixed root and eight necks")
    tracks = []
    for part in parts:
        bind = part['bind']
        # This export has reflected X/Z axes. A 180 degree rotation and
        # negative scale reconstruct the bind matrix including its handedness.
        if part['parent'] != -1 or abs(bind[:3, :3] - [[0,0,1],[0,1,0],[1,0,0]]).max() > 1e-4:
            raise ValueError(f"Unexpected bind axis {part['name']}")
        rest = (0., math.sqrt(.5), 0., -math.sqrt(.5))
        track = []
        for f in range(252 if ready else END+1):
            q = rest
            if part['name'] != 'root':
                q = product(rotation(*angles(part['name'], f, ready)), rest)
            track.append(dict(p=bind[3, :3], s=(-1.,-1.,-1.), q=q))
        tracks.append(track)
    raw = motion_bytes(parts, tracks)
    if ready:
        return raw
    # Combat clips still address the original eight samples per frame. The
    # roadMotion pose helper likewise takes logical frames, e.g. BOW / FINE.
    return raw[:-2] + struct.pack('>BH4sHfB', 1, 4, b'fine', 1, FINE, 0)


# Eye landmarks on the neutral EP198 sculpt, in model space. The frills nearly
# touch adjacent jaws. Distance through air binds the wrong face to the bow.
EYES = {
    'neck-1_0': (24, 80, 14), 'neck-1_1': (24, 68, 28),
    'neck-1_2': (19, 54, 43), 'neck-1_3': (14, 38, 52),
    'neck1_0': (15, 71, -24), 'neck1_1': (23, 67, -38),
    'neck1_2': (19, 55, -46), 'neck1_3': (13, 40, -53),
}


def bind_heads(mesh):
    """Fit the neck fans from geometry alone. Keep all UV seam copies together."""
    import numpy as np
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra
    from scipy.spatial import cKDTree

    points, ids = np.unique(mesh.points.round(3), axis=0, return_inverse=True)
    ids = ids.ravel()
    tri = ids[np.concatenate(mesh.faces)]
    edges = np.unique(np.vstack((tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]])), axis=0)
    a, b = edges.T
    length = np.maximum(.01, np.linalg.norm(points[a]-points[b], axis=1))
    graph = csr_matrix((length, (a, b)), shape=(len(points), len(points)))
    gap, seeds = cKDTree(points).query(list(EYES.values()))
    if gap.max() > 2.:
        raise ValueError("EP198 eyes no longer match the neutral mesh")
    dist = dijkstra(graph, directed=False, indices=seeds).T
    # A few frills are disconnected surfaces. Follow the nearest neck skin.
    linked = np.isfinite(dist.min(1))
    nearest = cKDTree(points[linked]).query(points[~linked])[1]
    dist[~linked] = dist[linked][nearest]
    # Measure along the fan. Rigid faces above the fork, a soft collar where
    # each stalk leaves the common hood, and fixed coils underneath.
    y, z = points[:, 1], abs(points[:, 2])
    along = y + .65*z
    t = np.clip((along-34.)/27., 0., 1.) * np.clip((y-16.)/16., 0., 1.)
    t = t*t*(3.-2.*t)
    blend = np.maximum(0., 1.-(dist-dist.min(1)[:, None])/16.)**2
    blend /= blend.sum(1)[:, None]
    weights = np.zeros((len(points), len(mesh.bones)))
    weights[:, [mesh.bones.index(k) for k in EYES]] = blend*t[:, None]
    weights[:, mesh.bones.index('root')] = 1.-t
    # Smooth only the fork. Leave the scales around each eye rigid.
    adj = graph.maximum(graph.T)
    adj.data = 1./adj.data
    total = np.asarray(adj.sum(1)).clip(min=1.e-6)
    soften = np.clip((66.-along)/14., 0., 1.) * np.clip((y-16.)/6., 0., 1.)
    for _ in range(18):
        weights += .48*soften[:, None]*(adj @ weights / total - weights)
    mesh.set_weights(weights[ids])
    return mesh


def build(output):
    from human_fit import Mesh, read
    parts = motion(FOE)
    target = output / 'resource' / (FOE + '.mdl')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(bind_heads(Mesh(read('resource/' + FOE + '.mdl'))).data)
    for key, ready in ((FOE, False), ('native_foe/fidget/EP198', True)):
        path = output / 'resource' / (key + '.mot')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(generate(parts, ready))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    build(parser.parse_args().output)
