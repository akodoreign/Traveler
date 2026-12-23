"""Does everybody's clothing fit? Sleeves that stay with the arms, headwear that sits on the head.

    python tools/human_fit_check.py                         # measure everything; exit code 1 if something is wrong
    python tools/human_fit_check.py --sheets FOLDER [WHAT]  # and draw it: people, outfits, hats, masks (default: all)

Covered: every human character and foe as the world shows them, and every playable character in every body item, every
piece of headwear and every mask. Works on the files alone; tools/human_fit_game.py takes pictures in the running game.
"""
import sys
from pathlib import Path

import numpy as np

import human_fit as h
import human_fit_hats as hats

STRESS = {"raised": h.swing(h.POSES["raised"]), "forward": h.swing(h.POSES["forward"]), "up": h.swing(h.POSES["up"]),
          "across": h.swing((60, -35, 60))}
TORN = 130          # edges of an outfit that may stretch in the four poses together (small tucks at the armpit)


def items(slot):
    gear = h.table("native_gear/gear.json")["items"]
    return [i for i, s in gear.items() if s == slot and i not in h.BANNED]


def torn(path):
    """How many edges above the hips are pulled out to more than twice their length when the arms move."""
    model, _ = h.mesh(path)
    rest, weights = model.points, model.weights()
    faces = np.vstack(model.faces).astype(int)
    edges = np.unique(np.sort(np.vstack((faces[:, :2], faces[:, 1:], faces[:, ::2])), 1), axis=0)
    edges = edges[rest[edges, 1].min(1) > 45]
    long = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1)
    count = 0
    for world in STRESS.values():
        moved = h.skin(rest, weights, model.bones, world)
        now = np.linalg.norm(moved[edges[:, 0]] - moved[edges[:, 1]], axis=1)
        count += int(((now - long > 5) & (now > 2.5 * long)).sum())
    return count


def surface(part):
    model, _ = h.mesh(part["path"])
    fit = part.get("fit") or (1, 1, 1, 0, 0, 0)
    return hats.surface(model.points * fit[:3] + fit[3:], model.faces), model


def height(parts, kind):
    """How far the top of the hat is above the eyes, and how far it may be: a hat that floats stands far above that."""
    hat = [p for p in parts if p["role"] == "hat"][0]
    face = [p for p in parts if p["role"] == "face"][0]["path"].split("/")[-1].split("_portrait_face")[0]
    if face not in hats.EYES:
        return 0., 1.
    return float(surface(hat)[0][:, 1].max() - hats.EYES[face]), {"A143": 8., "A172": 8., "A171": 25.}.get(kind, 17.5)


def seat(parts):
    """(daylight between head and hat, share of the hair sticking out of the hat, whether it hangs on the head bone)."""
    hat = [p for p in parts if p["role"] == "hat"][0]
    face = [p for p in parts if p["role"] == "face"][0]
    top, model = surface(hat)
    head, _ = surface(face)
    weights = model.weights()
    follows = weights[:, [b in ("head", "tail") for b in model.bones]].sum(1).min() > .99
    middle = np.median(head[abs(head[:, 1] - 110) < 3], 0)
    if np.ptp(top[:, 1]) < 9 or len(model.points) == 182:              # a band: how far it stands off, all the way round
        ring = top[top[:, 1] > top[:, 1].max() - 6]
        near = head[(head[:, 1] > ring[:, 1].min()) & (head[:, 1] < ring[:, 1].max())]
        turn = [((np.arctan2(p[:, 2] - middle[2], p[:, 0] - middle[0]) / np.pi + 1) * 18).astype(int) % 36
                for p in (ring, near)]
        far = [np.hypot(p[:, 2] - middle[2], p[:, 0] - middle[0]) for p in (ring, near)]
        gaps = [far[0][turn[0] == i].min() - np.quantile(far[1][turn[1] == i], .9)
                for i in range(36) if (turn[0] == i).any() and (turn[1] == i).any()]
        return float(np.median(gaps)), 0., follows
    cells = 24
    spot = [np.floor((p[:, [0, 2]] - middle[[0, 2]]) / 1.2 + cells / 2).astype(int) for p in (top, head)]
    keep = [((s >= 0) & (s < cells)).all(1) for s in spot]
    low, high, crown = np.full((cells, cells), np.inf), np.full((cells, cells), -np.inf), np.full((cells, cells), -np.inf)
    np.minimum.at(low, tuple(spot[0][keep[0]].T), top[keep[0], 1])
    np.maximum.at(high, tuple(spot[0][keep[0]].T), top[keep[0], 1])
    np.maximum.at(crown, tuple(spot[1][keep[1]].T), head[keep[1], 1])
    both = np.isfinite(low) & np.isfinite(crown)
    if not both.any():
        return 99., 1., follows
    rim = np.quantile(top[:, 1], .02) - crown[both].max()             # above zero: the whole hat hovers over the hair
    return float(max(rim, 0)), float((crown[both] > high[both] + 1).mean()), follows


def people():
    """{label: parts} of everyone as they stand in the world."""
    return {key: h.person(key, foe=foe) for key, foe in h.people().items()}


def wearing(slot):
    return {f"{key} {item}": h.person(key, {slot: item}) for key in hats.playable() for item in items(slot)}


def sheets(folder, wanted):
    from PIL import Image, ImageDraw
    rest = None
    views = {"people": (people, [(rest, 25), (STRESS["raised"], 0), (STRESS["forward"], 60)], (150, 200), (0, 66, 0), 1.6, 5),
             "outfits": (lambda: wearing("body"), [(STRESS["forward"], 60), (STRESS["raised"], 180)], (150, 180), (0, 66, 0), 1.5, 6),
             "hats": (lambda: wearing("head"), [(rest, 15), (rest, 90)], (150, 170), (0, 111, 0), 3.2, 6),
             "masks": (lambda: wearing("mask"), [(rest, 10), (rest, 65)], (110, 110), (3, 108, 0), 4.5, 9)}
    for name in wanted or views:
        cast, shots, size, middle, scale, across = views[name]
        tiles = []
        for label, parts in cast().items():
            tile = Image.fromarray(np.hstack([h.draw(h.triangles(parts, world), yaw, size, middle, scale) for world, yaw in shots]))
            ImageDraw.Draw(tile).text((3, 2), label, fill="white")
            tiles.append(np.asarray(tile))
        rows = across * 7
        for n in range(0, len(tiles), rows):
            page = tiles[n:n + rows]
            page += [np.zeros_like(page[0])] * (-len(page) % across)
            out = Path(folder) / f"check_{name}_{n // rows:02d}.png"
            Image.fromarray(np.vstack([np.hstack(page[i:i + across]) for i in range(0, len(page), across)])).save(out)
        print(f"{name}: {len(tiles)} drawn")


def main():
    if "--sheets" in sys.argv:
        i = sys.argv.index("--sheets")
        return sheets(sys.argv[i + 1], sys.argv[i + 2:])
    faults, outfits, hatted = [], {}, 0
    world, worn = people(), wearing("body")
    if "trav_mitsue" in world:
        worn |= {f"trav_mitsue {c}": h.person("trav_mitsue", {"costume": c})
                 for c in h.table("native_tailoring/index.json")["costumes"]}
    for label, parts in (world | worn).items():
        for part in parts:
            if part["role"] in ("outfit", "cape"):
                outfits.setdefault(part["path"], []).append(label)
    for path, who in sorted(outfits.items()):
        count = torn(path)
        if count > TORN:
            faults.append(f"{path}: {count} edges tear when the arms move; worn by {len(who)}: {', '.join(who[:6])}")
    heads = wearing("head")
    for label, parts in (world | heads).items():
        if not any(p["role"] == "hat" for p in parts):
            continue
        hatted += 1
        gap, out, follows = seat(parts)
        high, most = height(parts, label.split(" ")[-1])
        if high > most or gap > 1.2 or out > .08 or not follows:
            faults.append(f"{label}: hat {gap:.1f} off the head, its top {high:.1f} above the eyes, {out:.0%} of the hair outside, on the head bone: {follows}")
    masks = wearing("mask")
    faces = hats.playable()
    for label, parts in masks.items():
        key, item = label.split(" ")
        mask = next((p for p in parts if p["role"] == "mask"), None)
        if item in hats.HOLES and mask and f"{key}:{item}" not in h.table("native_tailoring/index.json")["maskFits"]:
            low = hats.EYES[faces[key].replace("_portrait_face", "")] - hats.HOLES[item] - (mask.get("fit") or [0] * 6)[4]
            if abs(low) > .8:
                faults.append(f"{label}: the eyeholes sit {low:.1f} below the eyes")
    print(f"{len(world)} characters, {len(worn)} character x outfit, {len(heads)} character x headwear, {len(masks)} character x mask; "
          f"{len(outfits)} outfit models, {hatted} hats measured")
    print("\n".join(faults) or "all fit")
    return bool(faults)


if __name__ == "__main__":
    sys.exit(main())
