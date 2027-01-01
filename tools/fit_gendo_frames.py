"""Seat the P102 gold spectacles on the new head. Read staged originals only.

    python tools/fit_gendo_frames.py

Writes three .mdl overrides under next514/frames for offline inspection.
The packed resources and the mask variants are never written.
"""
from pathlib import Path
import re

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import human_fit as hf

ROOT = Path(__file__).resolve().parents[1] / ".git/traveler-local/next514"
FOLDER = Path("resource/native_human")
FACE = "trav_gendo_modelled_portrait_face"
# Connected components in native vertex order, mirrored for each side and one bridge.
PARTS = [801, 90, 104, 104, 288, 72, 104, 81, 104] * 2 + [234]


def surface(tri, axis, queries):
    """Outermost native triangle intersection along X (face) or Y (ear)."""
    uv = np.delete(tri, axis, axis=2)
    low, high = uv.min(1), uv.max(1)
    depths = []
    def cross(a, b):
        return a[:, 0]*b[:, 1] - a[:, 1]*b[:, 0]
    for query in queries:
        hit = ((query >= low) & (query <= high)).all(1)
        a, b, c = uv[hit].transpose(1, 0, 2)
        det = cross(b-a, c-a)
        with np.errstate(divide="ignore", invalid="ignore"):
            u, v = cross(query-a, c-a)/det, cross(b-a, query-a)/det
        w = 1-u-v
        depth = (tri[hit, :, axis] * np.column_stack((w, u, v))).sum(1)
        depths.append(depth[(u >= 0) & (v >= 0) & (w >= 0)].max(initial=-np.inf))
    return np.array(depths)


def components(faces):
    ids, local = np.unique(faces, return_inverse=True)
    graph = coo_matrix((np.ones(faces.size), (local.ravel(), np.roll(local.reshape(-1, 3), 1, 1).ravel())),
                       shape=(len(ids), len(ids)))
    count, labels = connected_components(graph, directed=False)
    parts = [ids[labels == i] for i in range(count)]
    if [len(indices) for indices in parts] != PARTS:
        raise ValueError("Unexpected spectacles topology")
    return ids, parts


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-10)


def bend_arm(model, points, indices, hinge, ear):
    # The native tube has one wrap seam. Its first two rows are interleaved.
    rows = indices.reshape(-1, 9).copy()
    rows[:2] = indices[:18].reshape(9, 2).T
    old = points[rows[:, :8]].mean(1)
    side = np.sign(hinge[2])
    x = np.linspace(hinge[0], ear[0], len(rows))
    spine = PchipInterpolator([ear[0], -1.15, -.55, .3, 1.8, 3.6, hinge[0]],
                              [ear[1:], [107.64, side*5.49], [107.72, side*5.51],
                               [107.76, side*5.40], [107.79, side*5.03],
                               [107.81, side*4.54], hinge[1:]])
    new = np.column_stack((x, spine(x)))
    # Seat the wire just above the helix, allowing for the wire radius.
    skin = points[model.faces[0]]
    at = (x > -1.28) & (x < .15)
    gap = new[at, 1] - surface(skin, 1, new[at][:, [0, 2]])
    new[:, 1] += (.052 - gap.min()) * np.clip((2-x)/1.9, 0, 1)
    # Parallel transport each original tube section, including its shading vectors.
    a, b = unit(np.gradient(old, axis=0)), unit(np.gradient(new, axis=0))
    v = np.cross(a, b)[:, None, :]
    def rotate(vec):
        cross = np.cross(v, vec)
        return vec + cross + np.cross(v, cross)/(1+(a*b).sum(1)[:, None, None])
    points[rows] = new[:, None] + rotate(points[rows] - old[:, None])
    for key in (hf.NORMAL, 8):  # signed normalized normal and tangent, preserve tangent handedness
        stream = model.stream[key]
        stream[rows, :3] = np.rint(rotate(stream[rows, :3].astype(float))).clip(-32767, 32767)
    return new[-1] - old[-1]


def fit(model, index):
    ids, parts = components(model.faces[index])
    other = np.concatenate([f.ravel() for i, f in enumerate(model.faces) if i != index])
    assert not np.intersect1d(ids, other).size
    assert np.all(model.weights()[ids, model.bones.index("head")] == 1)
    p = model.points
    skin, eyes = p[model.faces[0]], p[np.unique(model.faces[2])]
    eye_z = np.mean([abs(eyes[eyes[:, 2]*s > 0, 2].mean()) for s in (-1, 1)])
    rim = p[parts[9]]
    middle = (rim.max(0)+rim.min(0))/2
    # Native units. Keep rim pitch and diameter. Bring back to 0.31 brow clearance.
    shift = np.array([6.05, 107.57, eye_z]) - middle
    bridge = parts[-1]
    p[bridge, :2] += shift[:2]
    p[bridge, 2] *= 1 + shift[2] / np.abs(p[bridge, 2]).max()
    for side, offset in [(-1, 0), (1, 9)]:
        rim, corner, hinge, screw, arm, hook, tip, wire, pad = parts[offset:offset+9]
        shift[2] = side*abs(shift[2])
        p[np.concatenate((rim, corner, hinge, screw))] += shift
        # Each nose pad seats independently. Interpolate its stem to the new rim.
        delta = np.array([0., shift[1], side*.06])
        moved = p[pad]+delta
        delta[0] = .006 + (surface(skin, 0, moved[:, 1:])-moved[:, 0]).max()
        p[pad] += delta
        t = np.clip((p[wire, 0]-5.84)/(6.41-5.84), 0, 1)
        p[wire] += delta + t[:, None]*(shift-delta)
        start = p[hinge].mean(0) - [.025, 0., 0.]
        change = bend_arm(model, p, arm, start, [-1.64, 107.31, side*5.395])
        p[np.r_[hook, tip]] += change
    assert np.isfinite(p[ids]).all()
    model.stream[hf.POSITION][ids] = p[ids]
    return ids


def main():
    for path in sorted((ROOT/"heads"/FOLDER).glob(FACE+"*.mdl")):
        names = re.findall(r'name = "([^"]+)"', path.with_suffix(".pm").read_text())
        if "worn" not in names:
            print("Skip", path.name)
            continue
        model = hf.Mesh(path.read_bytes())
        ids = fit(model, names.index("worn"))
        dest = ROOT/"frames"/FOLDER/path.name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(model.data)
        print(dest.name, len(ids), "rigid frame vertices")


if __name__ == "__main__":
    main()
