"""Export a character's solved 3-D skeleton as live part poses for the engine's runtime rig.

Instead of rasterizing frames, every pixel-art part goes into one atlas and each pose records where
that part's anchor lands, its rotation and its stretch. RokuganRig.sk draws the parts as separate
quads and interpolates between densely solved poses, so motion is continuous and equipment parts
can be swapped without rebaking.

py -3.12 -E tools\\rig_runtime.py trav_natsuko side_goro
"""
import argparse
import json
import math

import numpy as np
from PIL import Image

import rig3d
import rig3d_poses as poses
import rig3d_sheet as sheet

STEPS = 3                                       # solved poses per legacy sheet frame
OUT = rig3d.ROOT / "_tools" / "rpgcobo-tool" / "project" / "resource" / "rig"
PAD = 2


def slot(name):
    for suffix in ("_camera", "_heel"):
        name = name.replace(suffix, "")
    return "weapon" if name.startswith("weapon") else name.split("@")[0]


def polar(m):
    """M = R(theta) @ S @ F, with S symmetric and F an optional mirror on x."""
    flip = np.linalg.det(m) < 0
    if flip:
        m = m @ np.diag((-1., 1.))
    theta = math.atan2(m[1, 0] - m[0, 1], m[0, 0] + m[1, 1])
    c, s = math.cos(theta), math.sin(theta)
    sym = np.array(((c, s), (-s, c))) @ m
    return theta, (sym[0, 0], (sym[0, 1] + sym[1, 0]) / 2, sym[1, 1]), flip


class Export:
    def __init__(self, m):
        self.m = m
        self.images, self.index, self.texel = [], {}, {}

    def part(self, name, reveal):
        """Atlas index of a part; a partly sheathed blade gets its own masked copy."""
        part = self.m.parts[name]
        key = name if reveal is None else f"{name}@{round(reveal)}"
        if key not in self.index:
            pixels = part.pixels
            if reveal is not None:
                y, x = np.indices(pixels.shape[:2])
                hidden = (np.stack((x, y), -1) - part.anchor) @ rig3d.unit(part.sockets["tip"] - part.anchor)
                pixels = pixels.copy()
                pixels[hidden * part.scale > round(reveal)] = 0
            # Store the part at its on-screen size: one texel per sprite pixel keeps the pixel-art grain.
            size = (max(1, round(pixels.shape[1] * part.scale)), max(1, round(pixels.shape[0] * part.scale)))
            pixels = np.array(Image.fromarray(pixels).resize(size, Image.Resampling.NEAREST))
            anchor = (part.anchor + .5) * (size[0] / part.pixels.shape[1], size[1] / part.pixels.shape[0]) - .5
            ys, xs = np.nonzero(pixels[..., 3])
            box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
            self.index[key] = len(self.images)
            self.images.append((key, pixels[box[1]:box[3], box[0]:box[2]], anchor - box[:2]))
            self.texel[self.index[key]] = (size[0] / part.pixels.shape[1], size[1] / part.pixels.shape[0])
        return self.index[key]

    def projection(self, view):
        """The cast bake's final affine from the 208-wide layer canvas to the output cell."""
        m = self.m
        if not m.cast_proportions:
            return np.eye(2), np.zeros(2)
        f = m.frames[view]
        x, y, z = rig3d.CAST_SCALE
        width = x * f.c ** 2 + z * f.s ** 2
        ox, oy = rig3d.ORIGIN
        lin = np.diag((width, y))
        return lin, np.array((m.size[0] / 2 - width * ox, oy - y * oy))

    def pose(self, kind, index, count, view):
        kind, view = poses.VIEWS.get(kind, (kind, view))
        if kind in ("critical", "void_critical"):
            kind = poses.SPECIAL[self.m.family][kind == "void_critical"]
        c = poses.controls(kind, index, count, self.m.family)
        solved = self.m.solve(c, view, emote=kind in sheet.EMOTES)
        lin, move = self.projection(view)
        goro = self.m.fit_cast_head and self.m.key == "side_goro" and view is None
        out = []
        for _, part, matrix, at, reveal in sorted(solved.items, key=lambda item: item[0]):
            name = next(n for n, p in self.m.parts.items() if p is part)
            index = self.part(name, reveal)
            theta, sym, flip = polar(lin @ matrix @ np.diag(1 / np.array(self.texel[index])))
            at = lin @ at + move
            if goro and name in ("head", "hat"):
                at = at + (2, 0)
            out.append([slot(name), index, round(theta, 4),
                        *(round(v, 4) for v in sym), int(flip), round(float(at[0]), 2), round(float(at[1]), 2)])
        return out

    def run(self):
        clips, _ = sheet.plan()
        frames = []
        for _, kind, count, view in clips:
            for index in range(count):
                key = self.pose(kind, index, count, view)
                frames.append([key])
                for step in range(1, STEPS):
                    try:
                        frames[-1].append(self.pose(kind, index + step / STEPS, count, view))
                    except (ValueError, TypeError, IndexError):  # stepped poses and out-of-cell in-betweens keep the key
                        frames[-1].append(key)
        return frames

    def atlas(self):
        width = 512
        x = y = row = 0
        rects = []
        for _, pixels, _ in self.images:
            h, w = pixels.shape[:2]
            if x + w + PAD > width:
                x, y, row = 0, y + row + PAD, 0
            rects.append((x + PAD, y + PAD, w, h))
            x, row = x + w + PAD, max(row, h)
        image = Image.new("RGBA", (width, 1 << math.ceil(math.log2(y + row + 2 * PAD))))
        for (px, py, _, _), (_, pixels, _) in zip(rects, self.images):
            image.alpha_composite(Image.fromarray(pixels), (px, py))
        return image, rects


def export(m):
    key = m.key
    e = Export(m)
    frames = e.run()
    image, rects = e.atlas()
    OUT.mkdir(parents=True, exist_ok=True)
    image.save(OUT / f"{key}.png", optimize=True)
    data = {
        "atlas": f"/resource/rig/{key}.png", "size": list(image.size), "cell": list(e.m.size), "steps": STEPS,
        "parts": [[name, *rect, round(float(anchor[0]), 2), round(float(anchor[1]), 2)]
                  for (name, _, anchor), rect in zip(e.images, rects)],
        "frames": frames,
    }
    (OUT / f"{key}.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("keys", nargs="+", help="profile keys; with --looks, also every equipment look of these travelers")
    parser.add_argument("--looks", action="store_true")
    args = parser.parse_args()
    built = [sheet.mannequin(key) for key in args.keys]
    if args.looks:
        import rig3d_looks
        import gen_sprites2d as sprites
        built += [rig3d_looks.mannequin(*look) for look in rig3d_looks.looks()
                  if "trav_" + sprites.TRAVELERS[look[0]]["key"] in args.keys]
    for m in built:
        data = export(m)
        print(f"{m.key}: {len(data['parts'])} parts, {len(data['frames'])} frames x {STEPS}")


if __name__ == "__main__":
    main()
