"""Gather the Crane robe sleeves for the first voyage only.

Build from the packed L_rensei garment. The output lives beside it so the
original material sheets, under-body coverage and bone names all carry over.
"""
from pathlib import Path
import sys
import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
import human_fit as hf


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0., 1.)
    return t * t * (3. - 2. * t)


def gather(p):
    """Re-cut the long diagonal drop into a short folded working cuff."""
    x, y, z = p.T
    # The hanging seam runs from (-8,55) at the inner tip to (+4,66).
    edge = 62.35 + .86 * x
    up = smooth(75.5, edge, y)
    h = y + (65.35 - edge) * up
    roll = smooth(77., 65.7, h)
    # Leave room for the forearm inside the folds. The original brocade
    # and piping flow through them with their existing UVs.
    fold = .036 * np.sin(2.9 * (h - 65.) + .18 * x) * smooth(72., 67., h)
    width = 1. - .34 * roll + fold
    depth = 1. - .45 * roll + fold
    xx = (x + 1.75) * depth - 1.75 + .67 * roll
    zz = (np.abs(z) - 12.9) * width + 12.9 - .38 * roll
    return np.column_stack((xx, h, np.copysign(zz, z)))


def unit(rows):
    return rows / np.maximum(np.linalg.norm(rows, axis=1, keepdims=True), 1.e-9)


def gathered_mesh():
    mesh = hf.Mesh(hf.read("resource/native_tailoring/L_rensei.mdl"))
    weights = mesh.weights()
    arm = weights[:, [mesh.bones.index(n) for n in ("foreF", "foreN", "upperF", "upperN")]]
    active = (arm.sum(axis=1) > .5) & (mesh.points[:, 1] < 77.)
    p = mesh.points[active]
    assert len(p) > 5000 and np.min(p[:, 1]) > 54.
    # Push normals through the inverse transpose. Tangents follow the fabric.
    eps = .0001
    jac = np.stack([(gather(p + d) - gather(p - d)) / (2. * eps)
                    for d in np.eye(3) * eps], axis=-1)
    assert np.min(np.linalg.det(jac)) > .01, "inverted sleeve deformation"
    normals = mesh.stream[hf.NORMAL][active].astype(float)
    tangents = mesh.stream[8][active, :3].astype(float)
    n = unit(np.linalg.solve(jac.transpose(0, 2, 1), normals[:, :, None])[:, :, 0])
    t = (jac @ tangents[:, :, None])[:, :, 0]
    t = unit(t - n * np.sum(t * n, axis=1, keepdims=True))
    mesh.stream[hf.POSITION][active] = gather(p)
    mesh.stream[hf.NORMAL][active] = np.rint(n * 32767.)
    mesh.stream[8][active, :3] = np.rint(t * 32767.)
    return mesh


def build(root):
    path = Path(root)
    header = hf.read("resource/native_tailoring/L_rensei.pm")
    assert header.count(b"L_rensei.mdl") == 1
    model = gathered_mesh()
    (path / "commission_sleeves.mdl").write_bytes(model.data)
    (path / "commission_sleeves.pm").write_bytes(header.replace(b"L_rensei.mdl", b"commission_sleeves.mdl"))


if __name__ == "__main__":
    build(Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/resource/native_tailoring")
