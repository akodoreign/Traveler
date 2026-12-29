"""Build the original one-layer pattern for comparison on the production female rig.
The equipped kit now includes a second fitted skin surface. Keep the original
pattern under _art/preview so rebuilding it cannot replace the finished kit.
Compile svg_forge and hiruma_weave in tools/cpp first. Run from tools or the game root.
"""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

import build_mawashi as pattern
from heraldry import seal

BIN = Path(__file__).resolve().parent / "cpp/bin"
NAME = "mawashi_hiruma"


def fit():
    # Recut the shared production pattern, retaining the hip and armhole bindings.
    source = pattern.build("female", "plain")
    mesh = pattern.Mesh(source.bones)
    # Re-lay the crossed sports wrap around the existing measured chest.
    def grid(panel, width, u, v):
        data = panel.reshape(-1, width, panel.shape[-1])
        x, y = np.meshgrid(np.linspace(0., width-1, u), np.linspace(0., len(data)-1, v))
        ix = np.minimum(x.astype(int), width-2)
        iy = np.minimum(y.astype(int), len(data)-2)
        tx = (x-ix)[..., None]
        ty = (y-iy)[..., None]
        return ((1-ty) * ((1-tx)*data[iy, ix] + tx*data[iy, ix+1]) +
                ty * ((1-tx)*data[iy+1, ix] + tx*data[iy+1, ix+1]))

    def roll(points, weights, radius, cell):
        mesh.tube(points, radius, weights, cell, sides=8, squash=.74)

    top = grid(source.v[0], 97, 145, 79)
    weight = grid(source.w[0], 97, 145, 79)
    a, h = np.meshgrid(np.linspace(-np.pi, np.pi, 145), np.linspace(0., 1., 79))
    delta = h-.29-a*(1.54/(2*np.pi))
    fold = .15*np.exp(-((delta-.022)/.035)**2) - .052*np.exp(-((delta+.052)/.037)**2)
    fold += .075*np.cos(h*34+3*np.sin(3*a))*np.sin(a)**4
    fold += .14*np.exp(-((h-.064)/.032)**2)
    top[..., 0] += np.cos(a)*fold
    top[..., 2] += np.sin(a)*fold
    mesh.grid(top, weight.reshape(a.size, -1), "arm")
    for row in (0, -1):
        roll(top[row], weight[row], .117, "strap")
    # The yoke, high waist, shorts and ankle bindings retain their own skin weights.
    for i in range(1, 6):
        mesh.v.append(source.v[i].copy())
        mesh.w.append(source.w[i].copy())
        mesh.uv.append(source.uv[i].copy())
        offset = sum(map(len, mesh.v[:-1])) - sum(map(len, source.v[:i]))
        mesh.f.append(source.f[i]+offset)

    # Three turns of folded cotton. Constrain everything to the pelvis so that
    # the knot cannot follow the hanging robe bones during a throw.
    band = grid(source.v[6], 61, 157, 49)
    u, v = np.meshgrid(np.linspace(-np.pi, np.pi, 157), np.linspace(0., 1., 49))
    band[..., 1] += .31*np.sin(2*u+.5) + .18*np.sin(u*3.)*v
    pleat = .112*np.cos(6*np.pi*v+u) + .054*np.sin(12*np.pi*v+2*u)
    band[..., 0] += pleat*np.cos(u)
    band[..., 2] += pleat*np.sin(u)
    hip = mesh.bone(u.size, pelvis=1.)
    mesh.grid(band, hip, "belt", flip=True)
    for row in (4, 17, 33, 45):
        roll(band[row], hip[:157], .085, "knot" if row in (17, 33) else "strap")
    for i in (7, 8):
        path = source.v[i].reshape(-1, 11, 3)[1:-1, :-1].mean(axis=1)
        t = np.linspace(0, 1, 9)
        s = np.linspace(0, 1, 37)
        path = np.stack([np.interp(s, t, axis) for axis in path.T], axis=1)
        path[:, 2] *= .80
        path[:, 0] += .26*np.cos(2*np.pi*s)
        mesh.tube(path, 1.62+.24*np.sin(5*np.pi*s), mesh.bone(len(s), pelvis=1.),
                  "knot", sides=20, squash=.66, up=(0, 0, 1))
    return mesh


def export():
    mesh = fit()
    assert not any(w[:, i].any() for w in mesh.w for i, b in enumerate(mesh.bones) if b.startswith("skirt"))
    mesh.save(NAME, "hiruma")
    pm = pattern.OUT / (NAME+".pm")
    text = pm.read_text().replace("tex/lion/", "tex/crab/").replace("build_mawashi.py", "hiruma_sumai.py")
    pm.write_text(text, encoding="utf8", newline="\n")
    out = pattern.OUT/"tex/crab"/(NAME+".png")
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as tmp:
        src, badge, jobs = [Path(tmp)/name for name in ("crab.svg", "crab.png", "jobs.txt")]
        src.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="204" height="204" viewBox="0 0 204 204">'
                       + seal("crab",102,102,101) + '</svg>', encoding="utf8")
        jobs.write_text(f"png|{src.as_posix()}|{badge.as_posix()}|204|204\n", encoding="utf8")
        subprocess.run([BIN/"svg_forge.exe", "jobs", jobs], check=True)
        subprocess.run([BIN/"hiruma_weave.exe", badge, out], check=True)
    with Image.open(out) as atlas:
        assert atlas.size == (4096, 4096)


if __name__ == "__main__":
    pattern.OUT = Path(__file__).resolve().parents[1] / "_art/preview/hiruma_pattern"
    pattern.OUT.mkdir(parents=True, exist_ok=True)
    export()
