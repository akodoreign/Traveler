"""Vivid pass: give washed-out shared textures deep, saturated colour (user 2026-12-12: "search for washed out colors
and apply more vibrant version to them").

Measured with washout_audit.py (area-weighted effective colour per map).  The worst offender was ambient_buildings.py:
it stamps one raw ambientCG scan over ~110 clan textures, so every clan castle's timber is the same grey-brown
Planks023A (89,79,70), every plaster the same grey-white, and scene_palette's Iuchi story timber lost its amber.
build_clan_castles.py had per-clan colours (THEMES) but skipped them for any material with an ambientCG finish.

Each entry below tints a texture to a target sRGB mean, keeping its scanned pattern as a luma ratio about the median
(the Hida recipe), so grain, joints and lattice lines read but the colour is clean:
    out = target * clip(L / median(L), 0, 2.2) ** k        then the mean is pinned to the target.
  ("finish", role, rgb, k)  re-render the ambientCG finish (ambient_buildings.render_finish) at the texture's size;
  ("retone", rgb, k)        retone the texture's original bytes (the undo backup once one exists).

Every entry names the maps it is meant for; `apply` refuses if the live index uses the texture anywhere else.
Writes loose textures into native_environment/tex (loose wins over the pack), keeps the previous bytes in
vivid-undo/ and a receipt in vivid-undo/receipt.json.

python -E vivid_pass.py plan|apply [--only NAME ...]      python -E vivid_pass.py undo [--only NAME ...]
"""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parent / "scorpion-rework"), str(HERE)]
import env_io  # noqa: E402

LIVE_TEX = env_io.PROJ / env_io.ENV / "tex"
UNDO = HERE / "vivid-undo"
LUMA = np.array((.2126, .7152, .0722))

DOJI = tuple(f"M{n}" for n in range(505, 510)) + tuple(f"M{n}" for n in range(546, 557))
AKODO = tuple(f"M{n}" for n in range(510, 515)) + tuple(f"M{n}" for n in range(557, 568)) + ("M261",)
ISAWA = tuple(f"M{n}" for n in range(515, 520)) + tuple(f"M{n}" for n in range(568, 579))
KITSUKI = tuple(f"M{n}" for n in range(525, 530)) + tuple(f"M{n}" for n in range(590, 601))
CASTLES = DOJI + AKODO + ISAWA + KITSUKI + tuple(f"M{n}" for n in range(500, 505))   # kaiu_stone props on Hida 4F
KAIU = ("M171", "M174", "M175", "M177", "M346", "M391", "M417", "M457", "M810", "M818", "M866", "M868", "M991",
        "M101") + CASTLES

# Clan castle colours: deep dyes per clan (Crane blue, Lion gold, Phoenix indigo granite + vermilion timber,
# Dragon-family jade).  Kyuden Hida is the user's reference look and is left as it is.
VIVID = {
    # --- timber (ambientCG Planks023A, stained)
    "castle_doji_wood.png": (("finish", "wood", (34, 56, 94), .85), DOJI),
    "castle_akodo_wood.png": (("finish", "wood", (112, 66, 30), .85), AKODO),
    "castle_isawa_wood.png": (("finish", "wood", (114, 44, 30), .85), ISAWA),
    "castle_kitsuki_wood.png": (("finish", "wood", (40, 72, 54), .85), KITSUKI),
    # --- castle masonry (retone of the ishigaki scan)
    "castle_doji_stone.png": (("retone", (50, 74, 116), .9), DOJI),
    "castle_akodo_stone.png": (("retone", (118, 82, 40), .9), AKODO),
    "castle_isawa_stone.png": (("retone", (40, 60, 108), .9), ISAWA),
    "castle_kitsuki_stone.png": (("retone", (40, 84, 62), .9), KITSUKI),
    # --- courtyard gravel (the daylight-graded setts)
    "castle_doji_gravel_daylight_palette.png": (("retone", (150, 128, 92), .9), DOJI),
    "castle_akodo_gravel_daylight_palette.png": (("retone", (156, 120, 74), .9), AKODO),
    "castle_isawa_gravel_daylight_palette.png": (("retone", (150, 104, 66), .9), ISAWA),
    "castle_kitsuki_gravel_daylight_palette.png": (("retone", (132, 106, 72), .9), KITSUKI),
    # --- plaster and paper stay pale, but warm and alive rather than grey-dead
    "castle_doji_plaster.png": (("finish", "plaster", (226, 222, 202), .7), DOJI),
    "castle_akodo_plaster.png": (("finish", "plaster", (218, 192, 148), .7), AKODO),
    "castle_isawa_plaster.png": (("finish", "plaster", (222, 192, 146), .7), ISAWA),
    "castle_kitsuki_plaster.png": (("finish", "plaster", (216, 200, 160), .7), KITSUKI),
    "castle_doji_paper.png": (("finish", "paper", (220, 206, 168), 1.), DOJI),
    "castle_akodo_paper.png": (("finish", "paper", (220, 200, 156), 1.), AKODO),
    "castle_isawa_paper.png": (("finish", "paper", (222, 198, 158), 1.), ISAWA),
    "castle_kitsuki_paper.png": (("finish", "paper", (218, 204, 160), 1.), KITSUKI),
    # --- Kaiu kit (Kaiu Wall, Shinomen gate, Kudo / Bayushi teahouse): rich cedar, warm plaster, Crab slate
    "kaiu_wood.png": (("finish", "wood", (106, 60, 34), .85), KAIU),
    "kaiu_plaster.png": (("finish", "plaster", (222, 204, 168), .7), KAIU),
    "kudo_plaster.png": (("finish", "plaster", (224, 204, 166), .7), ("M346",)),
    "kaiu_stone.png": (("retone", (52, 70, 104), .9), KAIU),
    # --- Iuchi story timber: restore scene_palette's IUCHI_TONES, which ambient_buildings had overwritten
    "iuchi_board_a_story_palette.png": (("finish", "wood", (121, 77, 49), .85), ("M878", "M882")),
    "iuchi_beam_story_palette.png": (("finish", "beam", (63, 38, 50), .85), ("M878", "M882")),
    "iuchi_plaster.png": (("finish", "plaster", (214, 196, 170), .7), ("M878",)),
    # --- City of Masks battle street and temples: amber paving, red-lacquer timber, warm stone
    "kamen_market_walk.png": (("retone", (146, 104, 66), .9), ("M866",)),
    "kamen_temple_wood.png": (("finish", "wood", (104, 42, 28), .85), ("M868",)),
    "kamen_temple_floor.png": (("finish", "stone_slab", (112, 82, 62), .9), ("M867",)),
    "kamen_temple_wall.png": (("finish", "stone_granite", (118, 96, 80), .9), ("M867",)),
    # --- volcano ash: burnt umber, not cold grey (route-style volcanic palette)
    "furnace_ash.png": (("retone", (86, 56, 46), .9), ("M437", "M873", "M874", "M894")),
    # --- Shiro Hiruma keep stone: the Shadowlands cool slate, deepened (it read as flat grey-lilac)
    "hiruma_ishi_story_palette.png": (("retone", (62, 72, 116), .9), ("M461", "M462", "M463", "M808")),
    # --- Old Quarry cut faces: warm buff granite instead of dead grey
    "quarry_face.png": (("retone", (134, 104, 72), .9), ("M104", "M812")),
    # --- Cakon (Crane town) amber timber, as approved in the retrospective review
    "cakon_hut_plank.png": (("finish", "wood", (124, 78, 42), .85), None),
    "winter_river_cedar.png": (("finish", "wood", (100, 58, 34), .85), None),
    "cakon_hut_timber_daylight_palette.png": (("finish", "wood", (124, 78, 42), .85), None),
    # --- Cakon ground: the setts and river silt read pale grey in the haze despite their dark texture values
    "cakon_market_setts.png": (("retone", (44, 62, 98), .9), ("M417",)),
    "cakon_silt.png": (("retone", (76, 58, 34), .9), ("M414", "M415", "M418", "M419", "M884")),
}


def digest(b):
    return sha256(b).hexdigest()


def texture_users():
    """texture file name -> set of maps whose index row references it (terrain or placements)."""
    import washout_audit as wa
    idx = json.loads((env_io.PROJ / env_io.ENV / "index.json").read_bytes())
    users = {}
    for mid, row in idx.items():
        if not isinstance(row, dict):
            continue
        names = {row.get("terrain")} | {p[0] for p in row.get("placements", [])}
        for name in filter(None, names):
            for _m, tex, _rgb, _a in wa.asset(name):
                users.setdefault(Path(tex).name, set()).add(mid)
    return users


def original(name):
    """The bytes this pass started from: the undo backup if it exists, else the live (loose, then packed) file."""
    b = UNDO / "tex" / name
    return b.read_bytes() if b.exists() else env_io.read(env_io.ENV + "tex/" + name, stage_first=False)


def tint(base_rgb, alpha, target, k):
    luma = base_rgb @ LUMA
    w = alpha > 127 if alpha is not None else np.ones(luma.shape, bool)
    med = max(float(np.median(luma[w])), 1.)
    ratio = np.clip(luma / med, 0, 2.2) ** k
    out = np.asarray(target, float)[None, None, :] * ratio[..., None]
    for _ in range(3):                                  # pin the mean to the target despite clipping
        mean = out[w].mean(0)
        out = np.clip(out * (np.asarray(target) / np.maximum(mean, 1e-3)), 0, 255)
    return out


def render(name, recipe):
    src = Image.open(io.BytesIO(original(name)))
    alpha = np.asarray(src.convert("RGBA"))[..., 3] if ("A" in src.getbands() or "transparency" in src.info) else None
    if recipe[0] == "finish":
        from ambient_buildings import render_finish
        _, role, target, k = recipe
        base = np.asarray(render_finish(role, src.size), float)
    else:
        _, target, k = recipe
        base = np.asarray(src.convert("RGB"), float)
    out = np.uint8(np.round(tint(base, alpha, target, k)))
    im = Image.fromarray(out, "RGB")
    if alpha is not None:
        im.putalpha(Image.fromarray(alpha))
    buf = io.BytesIO()
    im.save(buf, format="PNG", compress_level=6)
    return buf.getvalue(), src.size


def mean_rgb(b):
    a = np.asarray(Image.open(io.BytesIO(b)).convert("RGB"), float)
    return [int(round(v)) for v in a.reshape(-1, 3).mean(0)]


def stain(name, image):
    """Hook for ambient_buildings.install / build_clan_castles: tint a freshly rendered finish if listed here."""
    entry = VIVID.get(name)
    if not entry or entry[0][0] != "finish":
        return image
    _, _role, target, k = entry[0]
    rgb = np.asarray(image.convert("RGB"), float)
    return Image.fromarray(np.uint8(np.round(tint(rgb, None, target, k))), "RGB")


def main():
    args = sys.argv[1:]
    action = args[0] if args else "plan"
    only = set(args[args.index("--only") + 1:]) if "--only" in args else None
    names = [n for n in VIVID if not only or n in only or n[:-4] in only]
    receipt_path = UNDO / "receipt.json"
    receipt = json.loads(receipt_path.read_text("utf-8")) if receipt_path.exists() else {}
    if action == "undo":
        for n in names:
            r = receipt.get(n)
            if not r:
                continue
            live = LIVE_TEX / n
            if r["was_loose"]:
                live.write_bytes((UNDO / "tex" / n).read_bytes())
            elif live.exists():
                live.unlink()                                  # the packed original shows again
            receipt.pop(n)
            print("restored", n)
        receipt_path.write_text(json.dumps(receipt, indent=1), "utf-8")
        return
    users = texture_users()
    problems = []
    for n in names:
        recipe, allowed = VIVID[n]
        u = users.get(n, set())
        extra = sorted(u - set(allowed)) if allowed is not None else []
        target = recipe[2] if recipe[0] == "finish" else recipe[1]
        print(f"{n:45s} -> {target}  users {len(u)}" + (f"  NOT CLEARED: {extra}" if extra else ""))
        if extra:
            problems.append(n)
    if action != "apply":
        return
    if problems:
        raise SystemExit(f"refusing: textures used outside their cleared maps: {problems}")
    (UNDO / "tex").mkdir(parents=True, exist_ok=True)
    for n in names:
        live = LIVE_TEX / n
        if n not in receipt:                                   # first application: keep the bytes we replace
            before = original(n)
            (UNDO / "tex" / n).write_bytes(before)
            receipt[n] = {"was_loose": live.exists(), "sha256_before": digest(before), "rgb_before": mean_rgb(before)}
        data, size = render(n, VIVID[n][0])
        live.write_bytes(data)
        receipt[n].update(sha256_after=digest(data), rgb_after=mean_rgb(data), size=list(size),
                          recipe=list(VIVID[n][0]), maps=sorted(users.get(n, ())))
        print(f"wrote {n}  {receipt[n]['rgb_before']} -> {receipt[n]['rgb_after']}")
    receipt_path.write_text(json.dumps(receipt, indent=1), "utf-8")


if __name__ == "__main__":
    main()
