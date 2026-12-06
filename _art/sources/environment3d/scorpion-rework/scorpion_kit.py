"""Shared kit for the Scorpion path map rework (user 2026-12-05).

References: Kyuden Hida's town and Maw gate (isawa-mountain/hida-overland, fit_overland_architecture.py) and the
Tortoise Cove tide entrance (isawa-mountain/tortoise-cove-interior). No new generated meshes: the gatehouse, leaves
and props are existing Comfy sources, retinted and refitted; everything else is built here from boxes and quads.

Run with the Comfy 3D Python (numpy, scipy, trimesh): C:/AI/comfy-3d/venv/Scripts/python.exe -E <builder>.py
Every new asset is named scorp2_* or mNNN_scorp2_* so a loose copy can never be shadowed by a packed file
(packed files take precedence outside the rtpack-dev-loose checkout).
"""
from hashlib import sha256
import json
from math import cos, pi, sin
import os
from pathlib import Path
import shutil
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
ART = HERE.parent
REPO = ART.parents[2]
LIVE = REPO / "_tools/rpgcobo-tool/project"
LIVE_ENV = LIVE / "resource/native_environment"
SURFACES = ART / "surface_sources"
STAGE = HERE / "stage/resource/native_environment"
sys.path[:0] = [str(ART), str(REPO / "tools")]

import export_coast  # noqa: E402

export_coast.STAGE = STAGE
(STAGE / "tex").mkdir(parents=True, exist_ok=True)
from export_coast import Geometry, export, write_model  # noqa: E402
from build_hoshi_stall import box  # noqa: E402
import voxelize_coast  # noqa: E402

PREFIX = "scorp2_"


# ---------------------------------------------------------------- materials
def scan_material(name, source, tint, contrast, blur=.5, size=512):
    """A scanned surface, retinted into the scene palette (the Hida recipe: keep the relief, set the colour)."""
    image = Image.open(SURFACES / source).convert("L").resize((size, size))
    smooth = np.asarray(image.filter(ImageFilter.GaussianBlur(blur)), dtype=float)
    detail = np.clip((smooth - np.median(smooth)) / max(4., smooth.std()), -1.7, 1.7)
    rgb = np.asarray(tint, dtype=float) * (1 + contrast * detail[..., None])
    Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(STAGE / "tex" / f"{name}.png")
    return name + ".png"


def normal_map(name, source="rock_01_nor_gl_1k.jpg", flatten=.42):
    image = Image.open(SURFACES / source).convert("RGB").resize((512, 512))
    n = np.asarray(image.filter(ImageFilter.GaussianBlur(.7)), dtype=float) / 127.5 - 1.
    n[..., :2] *= flatten
    n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
    Image.fromarray(np.uint8(np.clip(127.5 * (n + 1), 0, 255))).save(STAGE / "tex" / f"{name}.png")
    return name + ".png"


# Scorpion: true crimson and lacquer black over plum-dark stone (memory clan-colors-deep: dark saturated dyes).
CRIMSON = (156, 18, 34)
LACQUER = (24, 15, 19)
GOLD = (214, 160, 72)


def scorpion_emblem(draw, cx, cy, s, fill, width=None):
    """An original, symmetric stylised scorpion (body, pincers and a tail curled over the back)."""
    w = width or max(2, int(s * .09))
    draw.ellipse((cx - s * .22, cy - s * .30, cx + s * .22, cy + s * .26), fill=fill)          # carapace
    draw.ellipse((cx - s * .13, cy - s * .48, cx + s * .13, cy - s * .24), fill=fill)          # head
    for side in (-1, 1):
        for k in range(3):                                                                    # legs
            y = cy - s * .14 + k * s * .14
            draw.line((cx + side * s * .18, y, cx + side * s * .42, y - s * .06,
                       cx + side * s * .52, y + s * .08), fill=fill, width=w)
        # pincers: an arm reaching forward and a claw that opens outward
        draw.line((cx + side * s * .10, cy - s * .40, cx + side * s * .36, cy - s * .62,
                   cx + side * s * .40, cy - s * .80), fill=fill, width=w + 2)
        draw.pieslice((cx + side * s * .40 - s * .17, cy - s * .98, cx + side * s * .40 + s * .17, cy - s * .64),
                      200 if side < 0 else -20, 340 if side < 0 else 160, fill=fill)
    # the tail: segments down the body, then a hook back over the top with the sting
    pts = [(cx, cy + s * .24), (cx, cy + s * .46), (cx + s * .10, cy + s * .62), (cx + s * .26, cy + s * .66),
           (cx + s * .38, cy + s * .54)]
    for a, b in zip(pts, pts[1:]):
        draw.line((*a, *b), fill=fill, width=w + 3)
    draw.polygon([(cx + s * .34, cy + s * .50), (cx + s * .48, cy + s * .40), (cx + s * .44, cy + s * .58)],
                 fill=fill)


def banner_texture(name, main=CRIMSON, edge=LACQUER, mark=GOLD, size=(256, 768)):
    im = Image.new("RGB", size, main)
    draw = ImageDraw.Draw(im)
    w, h = size
    draw.rectangle((0, 0, w - 1, h - 1), outline=edge, width=18)
    draw.rectangle((30, 34, w - 31, h - 35), outline=mark, width=4)
    draw.rectangle((0, 0, w, int(h * .10)), fill=edge)                     # the black head band
    scorpion_emblem(draw, w // 2, int(h * .44), w * .62, mark)
    # a little cloth weave so it never reads as flat paint
    arr = np.asarray(im, dtype=float)
    yy, xx = np.indices(arr.shape[:2])
    arr *= (1 + .035 * np.sin(xx * 1.9) * np.cos(yy * 2.3))[..., None]
    Image.fromarray(np.uint8(np.clip(arr, 0, 255))).save(STAGE / "tex" / f"{name}.png")
    return name + ".png"


def hanging_cloth(name, texture, width=.50, length=2.2, segments=10):
    """A two-sided hanging banner, pivot at the top centre, hanging down (-y) so a sway reads as wind."""
    geom = Geometry()
    for i in range(segments):
        h0 = -length + i * length / segments
        h1 = h0 + length / segments
        s0 = .03 * sin(i * .6)
        s1 = .03 * sin((i + 1) * .6)
        quad = [(-width / 2, s0, h0), (width / 2, s0, h0), (width / 2, s1, h1), (-width / 2, s1, h1)]
        uv = [(0, i / segments), (1, i / segments), (1, (i + 1) / segments), (0, (i + 1) / segments)]
        geom.quad(quad, uv, name)
        geom.quad(quad[::-1], uv[::-1], name)
    box(geom, (-width / 2 - .05, -.035, -.02), (width + .10, .07, .07), name + "_pole", 1.)
    export(name, geom, {name: (texture, .95), name + "_pole": (texture, .7)})
    return name


# ---------------------------------------------------------------- Comfy meshes, refitted and retinted
def gradient_map(rgb, stops):
    """Map luminance through colour stops [(t, (r,g,b)), ...] while keeping the source's light and shade."""
    lum = rgb @ np.array([.299, .587, .114]) / 255.
    ts = np.array([t for t, _ in stops])
    cols = np.array([c for _, c in stops], dtype=float)
    out = np.empty(rgb.shape, dtype=float)
    for ch in range(3):
        out[..., ch] = np.interp(lum, ts, cols[:, ch])
    return out


def export_comfy(name, key, dims, *, piece=None, yaw=0.0, recolor=None, trim_white=False, drop_base=0.0):
    """fit_overland_architecture.export_mesh with an optional texture recolour (no stage/argv harness needed)."""
    file, mesh = voxelize_coast.mesh_source(key)
    vertices = mesh.vertices.copy()
    normals = mesh.vertex_normals.copy()
    rot = np.array([[np.cos(yaw), 0, np.sin(yaw)], [0, 1, 0], [-np.sin(yaw), 0, np.cos(yaw)]])
    vertices = vertices @ rot.T
    normals = normals @ rot.T
    lo, hi = vertices.min(axis=0), vertices.max(axis=0)
    unit = (vertices - lo) / (hi - lo)
    faces = mesh.faces
    texture = mesh.visual.material.baseColorTexture.convert("RGB")
    rgb = np.asarray(texture, dtype=float)
    if trim_white:
        uv = mesh.visual.uv
        c = np.clip(uv[faces].mean(axis=1), 0., 1.)
        px = rgb[np.rint((1. - c[:, 1]) * (rgb.shape[0] - 1)).astype(int),
                 np.rint(c[:, 0] * (rgb.shape[1] - 1)).astype(int)]
        tri = unit[faces, 1]
        flat = np.ptp(tri, axis=1) < .04
        low = tri.mean(axis=1) < .085
        white = (px.min(axis=1) > 209) & (np.ptp(px, axis=1) < 21)
        faces = faces[~(flat & low & white)]
    if drop_base:                                  # the generator's ground plate: faces wholly in the bottom slice
        faces = faces[unit[faces, 1].max(axis=1) > drop_base]
    pivot = .5
    if piece == "left":
        faces = faces[unit[faces, 0].mean(axis=1) < .5]
        unit[:, 0] = np.minimum(1., unit[:, 0] * 2.)
        pivot = 0.
    if piece == "right":
        faces = faces[unit[faces, 0].mean(axis=1) >= .5]
        unit[:, 0] = np.maximum(0., unit[:, 0] * 2. - 1.)
        pivot = 1.
    used, faces = np.unique(faces, return_inverse=True)
    scale = np.asarray(dims)
    unit = (unit - [pivot, 0., .5]) * scale
    normals *= ((hi - lo) / scale)
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-8)
    uv = mesh.visual.uv[used].copy()
    uv[:, 1] = 1. - uv[:, 1]
    if recolor is not None:
        rgb = recolor(rgb)
    Image.fromarray(np.uint8(np.clip(rgb, 0, 255))).save(STAGE / "tex" / f"{name}.png")
    write_model(name, unit[used], np.rint(normals[used] * 32767), uv, {name: faces.reshape(-1)},
                {name: (name + ".png", .90)})
    return {"source": file.name, "sha256": sha256(file.read_bytes()).hexdigest(), "triangles": int(faces.size // 3)}


# ---------------------------------------------------------------- install (loose, scoped, reversible)
def staged_files(names):
    """Every .pm/.mdl of these models plus the textures their materials name."""
    files = set()
    for n in names:
        for ext in (".pm", ".mdl"):
            files.add(n + ext)
        pm = (STAGE / f"{n}.pm").read_text(encoding="utf-8")
        for token in pm.split('"'):
            if token.startswith("tex/"):
                files.add(token)
    return sorted(files)


def install(rows, models, extra_textures=(), receipt=None):
    """Copy the staged models and textures into the live native_environment (loose; this checkout has
    rtpack-dev-loose) and replace only the given rows of index.json. A backup of the previous rows goes to the
    receipt, so the change can be reverted exactly."""
    files = staged_files(models) + [f"tex/{t}" for t in extra_textures]
    for rel in files:
        name = Path(rel).name
        assert name.startswith(PREFIX) or (name[0] == "m" and "_scorp2_" in name), rel
        src, dst = STAGE / rel, LIVE_ENV / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        if dst.suffix == ".png":                      # (2026-12-06) game-camera sizes: 2048 buildings/ground, else 1024
            big = any(k in name for k in ("scorp2_b_", "scorp2_mask_", "scorp2_bell_forge", "scorp2_market_stall",
                                          "scorp2_porch_shop", "scorp2_bayushi_gate", "scorp2_g_", "_scorp2_"))
            cap = 2048 if big else 1024
            im = Image.open(dst)
            if max(im.size) > cap:
                r = cap / max(im.size)
                im.resize((max(1, int(im.size[0] * r)), max(1, int(im.size[1] * r))), Image.LANCZOS).save(dst)
    path = LIVE_ENV / "index.json"
    for attempt in range(20):
        try:
            raw = path.read_bytes()
            index = json.loads(raw)
            before = {mid: index.get(mid) for mid in rows}
            index.update(rows)
            tmp = path.with_suffix(".json.scorp2tmp")
            tmp.write_bytes(json.dumps(index, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
            os.replace(tmp, path)
            break
        except (OSError, PermissionError):
            time.sleep(.5)
    else:
        raise RuntimeError("index.json stayed locked")
    if receipt:
        out = {"installed": files, "rows": sorted(rows), "previous_rows": before,
               "sha256": {rel: sha256((LIVE_ENV / rel).read_bytes()).hexdigest() for rel in files}}
        (HERE / receipt).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"installed {len(files)} files, rows {sorted(rows)}")
