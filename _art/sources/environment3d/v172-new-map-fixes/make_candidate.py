"""v172 candidate scenery + pack switch (unpublished): M180 occluding trees (between the road and the map camera, which sits on the low-z side looking toward +z) moved to the far side of the road (visual-only placements,
no collision: nav probe m180-nav shows ftop unchanged under every tree); M795/M796 pine supports from the edge variant;
active.json -> the edge-smoothed generation built with rt_packs --previous v171 --overlay."""
import hashlib, json, shutil
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
V = HERE.parent
R = Path(r"C:\Users\akodo\.copilot\session-state\b9a277d1-6c5f-4825-8df3-98228d9630e8\files\v171-install\_tools\rpgcobo-tool")
GEN = Path(r"E:\Traveler-staging\b9a277d1-6c5f-4825-8df3-98228d9630e8\v172-gen\v0bd562458069792248eb6165")
OUT = HERE / "out-cand"; OUT.mkdir(exist_ok=True)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
src = R / "project/resource/native_environment/index.json"
raw = src.read_bytes()
idx = json.loads(raw)
ftop = np.load(V / "m180_ftop.npy")
P = [(20, 29), (36, 29), (50, 30), (65, 34), (80, 40), (95, 46), (104, 50), (104, 56)]
def rz(x):
    for (x0, z0), (x1, z1) in zip(P, P[1:]):
        if x0 <= x <= x1 and x1 > x0: return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
TREES = ("smi_prop_cedar", "smi_prop_matsu")
pl = idx["M180"]["placements"]
moved, removed, occupied = [], [], [(p[1] * 2, p[3] * 2) for p in pl]
def spot(k, x, zs):
    for tz in zs:
        for dx in (0, 2, -2, 4, -4, 6, -6):
            nx = x + dx
            if not (0 <= int(tz) < ftop.shape[0] and 0 <= int(nx) < ftop.shape[1]) or ftop[int(tz), int(nx)] != 3: continue
            if abs(tz - (rz(nx) if rz(nx) is not None else 1e9)) < 6: continue
            if all((nx - ox) ** 2 + (tz - oz) ** 2 >= 3.5 ** 2 for j, (ox, oz) in enumerate(occupied) if j != k and j not in removed_idx):
                return nx, float(tz)
removed_idx = set()
for k, p in enumerate(pl):
    if p[0] not in TREES: continue
    x, z = p[1] * 2, p[3] * 2; r = rz(x)
    if r is None or not (-22 <= z - r < 2): continue
    # far side of the road first (behind the walker), then far out on the camera side, else thin it out
    hit = spot(k, x, np.arange(r + 7, ftop.shape[0] - 1, 1.0)) or spot(k, x, np.arange(r - 26, 0, -1.0))
    old = list(p)
    if hit is None:
        removed_idx.add(k); removed.append({"name": p[0], "at_m": old[1:4]}); continue
    nx, tz = hit; p[1], p[3] = round(nx / 2, 2), round(tz / 2, 2); occupied[k] = (nx, tz)
    moved.append({"name": p[0], "from_m": old[1:4], "to_m": p[1:4]})
idx["M180"]["placements"] = [p for k, p in enumerate(pl) if k not in removed_idx]
edge_rows = json.loads((V / "isawa-edge/edge/rows.json").read_text())
for mid in ("M795", "M796"):
    idx[mid] = edge_rows[mid]
# keep the file's own serialisation style
text = json.dumps(idx, indent=None, separators=(", ", ": ")) if b"\n" not in raw.strip() else json.dumps(idx, indent=2)
(OUT / "index.json").write_text(text, encoding="utf-8", newline="\n")
shutil.copyfile(GEN / "active.json", OUT / "active.json")
man = {"install_relative": {"index.json": "resource/native_environment/index.json", "active.json": "rtpacks/active.json"},
       "src_sha256": {"index.json": sha(src), "active.json": sha(R / "project/rtpacks/active.json")},
       "out_sha256": {n: sha(OUT / n) for n in ("index.json", "active.json")},
       "generation": GEN.name, "generation_dir": str(GEN), "m180_moved_trees": moved, "m180_removed_trees": removed}
(OUT / "cand-manifest.json").write_text(json.dumps(man, indent=1))
print(len(moved), "trees moved", len(removed), "removed"); print(json.dumps(moved[:3]))
