"""Edge-smoothing variant of refine_isawa_ridges.stage_refinement (render mesh only).

* Walkable top faces of the trail/snow strip use one baked per-map floor atlas; the
  trail/snow boundary follows a smoothed, slightly irregular road mask instead of block edges.
* The rock skin uses the established continuous toe (toe_material = floor atlas), so the
  rock meets the walk strip through a rounded, floor-coloured grade rather than a block outline.
* The skin is clamped below every touching walk-cell floor so it never pokes through stairs.
World files, collision, events, placements and stair risers are unchanged.
"""
from copy import deepcopy
from functools import partial
import json
import shutil
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates

PX = 16  # atlas pixels per block (0.5 m)
TILE = 2.6  # world_mesh tiling for extra styles


def install(refine):
    import importlib.util
    from pathlib import Path
    src = Path(refine.__file__).resolve().parents[1] / "fever-overland/sculpt_ridge.py"
    spec = importlib.util.spec_from_file_location("sculpt_ridge_toe", src)
    sr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sr)
    stage, NAMES, export_coast, world_mesh = refine.stage, refine.NAMES, refine.export_coast, refine.world_mesh

    def floor_atlas(gm, w, mesh, key, snow, trail):
        d, wd = w.d * PX, w.w * PX
        z, x = np.indices((d, wd), dtype=float)
        zm, xm = (z + .5) / PX * .5, (x + .5) / PX * .5  # metres

        def tiled(name):
            img = Image.open(refine.OVERLAY / "tex" / (name + ".png")).convert("RGB")
            n = int(round(TILE * 2 * PX))
            arr = np.asarray(img.resize((n, n), Image.Resampling.LANCZOS), dtype=float)
            rows = ((1. - (zm / TILE) % 1.) * n).astype(int) % n
            cols = (((xm / TILE) % 1.) * n).astype(int) % n
            return arr[rows, cols]

        road = np.kron((w.blk == gm.ROAD).astype(float), np.ones((PX, PX)))
        wobble = .07 * np.sin(xm * 1.9 + zm * 1.3) + .05 * np.cos(xm * .83 - zm * 2.4)
        blend = sr.softstep(.36, .64, gaussian_filter(road, .62 * PX) + wobble)[..., None]
        sn, tr = tiled(snow), tiled(trail)
        rgb = sn + (tr - sn) * blend
        Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(refine.OVERLAY / "tex" / (key + ".png"))
        n = 0
        for i, mat in enumerate(mesh.materials):
            if mat not in (snow, trail):
                continue
            pts = np.asarray([mesh.vertices[j] for j in mesh.faces[i]])
            if np.ptp(pts[:, 2]) < .002:
                normal = np.cross(pts[1] - pts[0], pts[2] - pts[0])
                if normal[2] > 0:
                    mesh.materials[i] = key
                    mesh.uvs[i] = [(a / (w.w * .5), 1. - b / (w.d * .5)) for a, b, _ in pts]
                    n += 1
        return n

    def append_rock(mesh, world, rock, stone, snow, *, stage, materials, normal_maps,
                    peak, foreground, front_slope, toe_material):
        source, depth = sr.ridge_height(world, rock, peak=peak, foreground=foreground, continuous_toe=True)
        zs, xs = np.meshgrid(np.arange(world.d * 2 + 1) * .25, np.arange(world.w * 2 + 1) * .25, indexing="ij")
        y = sr.sampled(source, xs, zs)
        reach = sr.sampled(depth, xs, zs)
        # Clamp each sample below every walk cell it touches (cell edges touch two/four cells).
        floor = np.where(rock, np.inf, (world.hgt + 1) * .5 - .10)
        pad = np.pad(floor, 1, constant_values=np.inf)
        cap = np.full(y.shape, np.inf)
        for i in range(y.shape[0]):
            rs = [(i - 1) // 2] if i % 2 else [i // 2 - 1, i // 2]
            for j in range(y.shape[1]):
                cs = [(j - 1) // 2] if j % 2 else [j // 2 - 1, j // 2]
                cap[i, j] = min(pad[r + 1, c + 1] for r in rs for c in cs)
        y = np.minimum(y, cap)
        mask = reach > -.9
        u = np.c_[np.zeros(len(zs)), np.cumsum(np.hypot(.25, np.diff(y, axis=1)), axis=1)] / 4.4
        v = np.r_[np.zeros((1, len(xs[0]))), np.cumsum(np.hypot(.25, np.diff(y, axis=0)), axis=0)] / 4.0
        coords = ((0, 0), (0, 1), (1, 1), (1, 0))
        soft_snow = ((.61 * np.sin(xs * .58 + zs * .66) + .35 * np.cos(xs * .33 - zs * .52))
                     + .19 * np.sin(xs * 1.73 + zs * .94))
        snow_amount = sr.softstep(2.9, 5.65, reach - .71 * soft_snow) * sr.softstep(-.55, .51, soft_snow)
        toe_fade = sr.softstep(.62, 2.38, reach)
        material = sr.cliff_atlas(world, u, v, snow_amount, stage, stone, snow, materials, normal_maps,
                                  toe_material, toe_fade)
        width, depth_m = world.w * .5, world.d * .5
        for z, x in np.argwhere(mask[:-1, :-1] | mask[:-1, 1:] | mask[1:, 1:] | mask[1:, :-1]):
            cells = [(z + dz, x + dx) for dz, dx in coords]
            points = [(xs[a, b], zs[a, b], y[a, b]) for a, b in cells]
            mesh.quad(points, [(a / width, 1. - b / depth_m) for a, b, _ in points], material)
        bench = float((world.hgt[~rock].min() + 1) * .5 - .09)
        floor_q = [(0., 0., bench), (width, 0., bench), (width, depth_m, bench), (0., depth_m, bench)]
        mesh.quad(floor_q, [(a / 3.8, b / 3.8) for a, b, _ in floor_q], stone)
        if front_slope:
            for col in range(0, len(xs[0]) - 1):
                x0, x1 = xs[0, col], xs[0, col + 1]
                y0, y1 = y[0, col], y[0, col + 1]
                rim = [(x0, -3.8, max(bench - .45, y0 - 1.13)), (x1, -3.8, max(bench - .45, y1 - 1.13)),
                       (x1, 0., y1), (x0, 0., y0)]
                mesh.quad(rim, [(a / 4.4, (b + c * .6) / 4.) for a, b, c in rim], stone)
        capped = np.minimum(source, np.where(np.isfinite(floor), floor, np.inf))
        return partial(sr.sampled, capped), material

    def stage_refinement():
        sys.path.insert(0, str(stage.REPO / "tools"))
        import gen_maps as gm
        export_coast.STAGE = refine.OVERLAY
        active = json.loads((stage.LIVE / stage.SCENERY).read_bytes())
        rows, report = {}, {}
        style = {gm.SNOW: NAMES["snow"], gm.ROAD: NAMES["trail"], gm.STONE: NAMES["rock"],
                 gm.STONEW: NAMES["vein"], gm.SL_GROUND: NAMES["taint"]}
        for mid in refine.MAPS:
            w, _ = gm.make(mid)
            distance, nearest = distance_transform_edt(w.blk != gm.ROAD, return_indices=True)
            route_height = w.hgt[tuple(nearest)]
            protected = (distance <= 2.42) & (np.abs(w.hgt - route_height) <= 1)
            rock = ~protected
            walk = deepcopy(w)
            walk.blk[rock] = 0
            walk.objs = [o for o in walk.objs if o.get("blk") not in (gm.TORII, gm.DARKWOOD)]
            mesh = world_mesh(gm, walk, style)
            key = active[mid]["terrain"]
            stone = NAMES["rock"] if mid == "M795" else NAMES["taint"]
            mats = {name: (name + ".png", .92) for name in style.values()}
            mats["cliff"] = mats[NAMES["rock"]]
            normals = {name: "isawa_mountain_relief_n.png" for name in
                       (NAMES["rock"], NAMES["vein"], NAMES["taint"], "cliff")}
            fkey = mid.lower() + "_walk_floor"
            nfloor = floor_atlas(gm, w, mesh, fkey, NAMES["snow"], NAMES["trail"])
            mats[fkey] = (fkey + ".png", .92)
            support, ridge = append_rock(mesh, w, rock, stone, NAMES["snow"], stage=refine.OVERLAY,
                                         materials=mats, normal_maps=normals, peak=1.38, foreground=.87,
                                         front_slope=True, toe_material=fkey)
            export_coast.export(key, mesh, mats, normal_maps=normals, smooth_materials=(ridge, stone))
            row = deepcopy(active[mid])
            for prop in row["placements"]:
                name, x, _, z, *_ = prop
                if name == "castle_snow_pine" and rock[int(2 * z), int(2 * x)]:
                    prop[2] = round(float(support(x, z)), 5)
            rows[mid] = row
            report[mid] = {"floor_faces": nfloor, "atlas": fkey}
        stage.write(refine.ROOT / "rows.json", json.dumps(rows, indent=2))
        print("EDGE", report)

    refine.stage_refinement = stage_refinement
