"""Offline sampling of native environment meshes at gameplay block centres."""
import numpy as np


def heights(model, surfaces, W, D):
    """Rasterize the triangles at actual block centres. Do not count plants or stones as sand."""
    high = np.full((D, W), -np.inf)
    points = model.points
    for f in surfaces:
        triangles = points[model.faces[f]]
        lower = np.ceil(triangles.min(1) * 2 - .5001).astype(int)
        upper = np.floor(triangles.max(1) * 2 - .4999).astype(int)
        for i in np.flatnonzero((upper[:, [0, 2]] >= lower[:, [0, 2]]).all(1)):
            a, b, c = triangles[i]
            u, v = b - a, c - a
            det = u[0]*v[2] - u[2]*v[0]
            if abs(det) < 1.e-9:
                continue
            for z in range(max(0, lower[i, 2]), min(D, upper[i, 2] + 1)):
                for x in range(max(0, lower[i, 0]), min(W, upper[i, 0] + 1)):
                    dx, dz = x*.5 + .25 - a[0], z*.5 + .25 - a[2]
                    s = (dx*v[2] - dz*v[0]) / det
                    t = (dz*u[0] - dx*u[2]) / det
                    if min(s, t, 1-s-t) >= -1.e-5:
                        high[z, x] = max(high[z, x], a[1] + s*u[1] + t*v[1])
    return high
