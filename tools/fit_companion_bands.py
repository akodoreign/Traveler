"""Fit the P120 cotton tie and P141 gold circlet to packed hair cross sections.

Writes offline accessory overrides to next514/bands. The heads and body stay untouched.
"""
from pathlib import Path
import re

import numpy as np
from scipy.interpolate import CubicSpline, RectBivariateSpline
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import ConvexHull

import human_fit as hf

DEST = Path(__file__).resolve().parents[1] / ".git/traveler-local/next514/bands/resource/native_human"
ANGLES = np.linspace(-np.pi, np.pi, 181)


def polar(p):
    return np.arctan2(p[:, 2], p[:, 0]), np.hypot(p[:, 0], p[:, 2])


def hair_envelope(head):
    """Enclose the full hair volume so the band bridges the spaces between locks."""
    tris = head.points[np.concatenate([head.faces[0], head.faces[-1]])]
    edge = np.stack([tris, np.roll(tris, -1, axis=1)], 2).reshape(-1, 2, 3)
    lo, hi = edge[:, :, 1].min(1), edge[:, :, 1].max(1)
    levels = np.arange(108.5, 113.51, .125)
    direction = np.stack((np.cos(ANGLES), np.sin(ANGLES)))
    radii = []
    for y in levels:
        a, b = edge[(lo <= y) & (hi > y)].transpose(1, 0, 2)
        xz = (a+(b-a)*((y-a[:, 1])/(b[:, 1]-a[:, 1]))[:, None])[:, [0, 2]]
        planes = ConvexHull(xz).equations
        limit = (-planes[:, 2:3]) / np.maximum(planes[:, :2] @ direction, 1e-9)
        radii.append(limit.min(0))
    smoothed = gaussian_filter1d(np.array(radii)[:, :-1], 2, axis=1, mode="wrap")
    smoothed += np.max(radii-np.column_stack((smoothed, smoothed[:, 0])), axis=1)[:, None] * .5
    return RectBivariateSpline(levels, ANGLES, np.column_stack((smoothed, smoothed[:, 0])))


def old_inner(p):
    """Smooth local quadratic through the inner surface, retaining bevels and folds."""
    angle, radius = polar(p)
    fits = []
    for a in ANGLES[:-1]:
        d = np.angle(np.exp(1j*(angle-a)))
        ix = np.abs(d)<.18
        x = d[ix]
        y = p[ix, 1]-111.
        w = np.exp(-.5*(x/.085)**2)
        design = np.column_stack((np.ones_like(x), y, y*y, x, x*y, x*x))
        fits.append(np.linalg.lstsq(design*w[:, None], radius[ix]*w, rcond=None)[0][:3])
    return CubicSpline(ANGLES, [*fits, fits[0]], bc_type="periodic")


def unit(p):
    return p/np.maximum(1e-9, np.linalg.norm(p, axis=-1, keepdims=True))


def fit(key, drop):
    person = hf.table("native_human/index.json")[key]
    name = person["portraitAccessories"][0]["mesh"]
    head, mats = hf.mesh("native_human/"+person["face"])
    assert mats[-1]["name"] == "hair"
    base = "resource/native_human/"+name
    band = hf.Mesh(hf.read(base+".mdl"))
    assert band.bones == ["head"]
    points = band.points
    cotton = key == "side_sachiko"
    if cotton:
        assert len(points) == 3030
        loop = np.arange(17*121)
        inner = loop.reshape(17, 121)[6:11, :-1].ravel()
    else:
        loop = np.unique(np.concatenate(band.faces[:3]))
        inner = np.unique(band.faces[2])
    envelope = hair_envelope(head)
    old = old_inner(points[inner])

    def deform(p):
        angle, radius = polar(p)
        a, b, c = old(angle).T
        y = p[:, 1]-111.
        fitted = p.copy()
        fitted[:, 1] -= drop
        shift = envelope.ev(fitted[:, 1], angle) - (a+y*(b+y*c))
        fitted[:, [0, 2]] *= (1+(shift-.025)/radius)[:, None]
        return fitted

    # Keep the tied ends or crest rigid, translated along with the fastening.
    anchor = np.array([[-7.7, 110., 0.] if cotton else [5.05, 113.36, 0.]])
    out = points + (deform(anchor)-anchor)
    p = points[loop]
    out[loop] = deform(p)
    # Carry the original split shading normals with the inverse transpose.
    jac = np.stack([(deform(p+h)-deform(p-h))/.002 for h in np.eye(3)*.001], axis=2)
    assert np.linalg.det(jac).min() > .35
    for attr in (hf.NORMAL, 8):
        if attr in band.stream:
            stream = band.stream[attr]
            source = stream[loop, :3].astype(float)
            mat = jac if attr == 8 else np.linalg.inv(jac).transpose(0, 2, 1)
            stream[loop, :3] = np.rint(32767*unit(np.einsum("nij,nj->ni", mat, source)))
    band.stream[hf.POSITION][:] = out
    for geom in [points, out]:
        theta, radius = polar(geom[inner])
        print(name, "inner gap", np.percentile(radius-envelope.ev(geom[inner, 1], theta), [0, 50, 100]))
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST/(name+".mdl")).write_bytes(band.data)
    if not cotton:
        # The original gold descriptor has a tight bounding volume.
        pm = hf.read(base+".pm")
        bounds = np.r_[(out.max(0)+out.min(0))/2, np.ptp(out, axis=0)/2 + .02]
        text = ("bnd = [" + ", ".join(f"{v:.6f}" for v in bounds) + "]").encode()
        updated, count = re.subn(rb"bnd = \[[^\]]+\]", text, pm)
        assert count == 1
        (DEST/(name+".pm")).write_bytes(updated)
    return head, band


if __name__ == "__main__":
    fit("side_sachiko", -.05)
    fit("side_hanae", 1.67)
