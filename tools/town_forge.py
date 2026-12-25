"""The things of the lively towns, made by tools/cpp/town_forge.cpp.

    venv/Scripts/python -X utf8 -E tools/town_forge.py [paint] [WORD ...]     -> E:/TravelerStage/remaster/out/resource/town/

NAME: (kind, settings). "held" ones hang on the figure's "weapon" bone (the motions of town.mot lead it).
Units: 113 = a person; the game draws them at UNIT metres (RokuganTownLife.sk).
"""
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
OUT = Path("E:/TravelerStage/remaster/out/resource/town")
TEX = "/resource/town/tex/town"
HELD = {
    "h_broom": ("broom", {}), "h_hoe": ("hoe", {}), "h_mallet": ("mallet", {}), "h_hammer": ("hammer", {}), "h_rod": ("rodline", {}), "h_spool": ("spool", {}),
    "h_sprouts": ("sprouts", {}), "h_ladle": ("ladle", {}), "h_lamp": ("lampstick", {}), "h_spear": ("spear", {}), "h_spear_blue": ("spear", {"color": "2c3e66", "tassel": "3c78c8"}),
    "h_fan": ("uchiwa", {}), "h_fan_blue": ("uchiwa", {"color": "2f62a8", "seed": 2}),
    "h_cup": ("cup", {}), "h_cup_red": ("cup", {"color": "b8402c", "fill": "f4efe0"}),
    "h_yoke_water": ("yoke", {}), "h_yoke_greens": ("yoke", {"load": 1}), "h_yoke_fish": ("yoke", {"load": 4}), "h_yoke_radish": ("yoke", {"load": 2, "seed": 3}),
    **{f"h_tray_{n}": ("tray", {"goods": k, "seed": k + 1}) for k, n in enumerate(("greens", "radish", "persimmon", "fish", "aubergine", "buns", "rice", "cloth"))},
    "h_load_wood": ("backload", {}), "h_load_greens": ("backload", {"sticks": 0, "goods": 0}), "h_load_persimmon": ("backload", {"sticks": 0, "goods": 2, "seed": 4}), "h_load_cloth": ("backload", {"sticks": 0, "goods": 7}),
}
WORLD = {
    "pail": ("pail", {}), "washtub": ("washtub", {}), "dryline_a": ("dryline", {"cloths": 4, "seed": 1}), "dryline_b": ("dryline", {"cloths": 3, "seed": 4, "length": 96}), "dryline_c": ("dryline", {"cloths": 5, "seed": 6, "length": 150}),
    "anvil": ("anvil", {}), "forge": ("forge", {}), "usu": ("usu", {}), "top_red": ("top", {}), "top_blue": ("top", {"color": "2f72c0"}), "kite_red": ("kite", {}), "kite_blue": ("kite", {"color": "2f72c0", "seed": 2}), "kite_gold": ("kite", {"color": "e8a82c", "seed": 3}), "string": ("string", {}),
    "stand_greens": ("stand", {"goods": "0,1,4", "color": "3f7f52"}), "stand_fish": ("stand", {"goods": "3,3,3", "color": "2f62a8", "seed": 2}), "stand_fruit": ("stand", {"goods": "2,0,2", "color": "c8602c", "cloth": "stripes", "seed": 3}), "stand_cloth": ("stand", {"goods": "7,7,7", "color": "8a4ca0", "cloth": "crests", "seed": 4}), "stand_buns": ("stand", {"goods": "5,6,5", "color": "b8402c", "cloth": "stripes", "seed": 5}),
    "awning_red": ("awning", {}), "awning_blue": ("awning", {"color": "2f62a8"}), "awning_green": ("awning", {"color": "4a8a52"}), "awning_gold": ("awning", {"color": "d08a2c"}),
    "steamer": ("steamer", {}), "kamado": ("kamado", {}),
    **{f"noren_{n}": ("noren", {"color": c, "mark": m, "seed": m + 1}) for n, c, m in (("blue", "23508e", 0), ("red", "b0342a", 2), ("green", "35704a", 3), ("violet", "68408e", 1), ("gold", "b8782c", 3), ("sky", "3f8ab0", 1))},
    **{f"nobori_{n}": ("nobori", {"color": c, "mark": m, "seed": m + 1}) for n, c, m in (("red", "c23c2c", 0), ("blue", "2f62a8", 1), ("green", "3f7f52", 3), ("gold", "c8862c", 2), ("violet", "744c9c", 0))},
    "lanterns_poles": ("lanterns", {}), "lanterns_eaves": ("lanterns", {"poles": 0, "length": 150, "height": 16, "count": 5}), "chochin": ("chochin", {}), "chochin_red": ("chochin", {"paper": "ff9a78"}),
    **{f"pot_{n}": ("pot", {"flower": k, "pot": c, "seed": k + 2}) for n, k, c in (("chrysanthemum", 0, "3f6d92"), ("camellia", 1, "7a4a36"), ("iris", 2, "5c7d56"), ("morning", 3, "8c5a3a"), ("maple", 4, "3a5e6e"), ("narcissus", 5, "a83c30"))},
    "pot_camellia_white": ("pot", {"flower": 1, "white": .9, "pot": "3f6d92", "seed": 9}),
    "barrels": ("barrels", {}), "bales": ("bales", {}), "firewood": ("firewood", {}), "bench": ("bench", {}), "bench_blue": ("bench", {"cloth": "2f62a8", "tea": 0}), "parasol": ("parasol", {}), "parasol_gold": ("parasol", {"color": "e0a030"}),
    "rack_persimmon": ("rack", {}), "rack_radish": ("rack", {"goods": 1, "seed": 2}), "rack_fish": ("rack", {"goods": 3, "seed": 3}), "jars": ("jars", {}), "jars_b": ("jars", {"seed": 3}), "crates_fruit": ("crates", {}), "crates_greens": ("crates", {"goods": 0, "seed": 2}), "leaves": ("leaves", {}), "shrine": ("shrine", {}),
    **{f"{n}_{p}": ("cat", {"part": p, "seed": q, **kw}) for n, q, kw in (("cat", 1, {}), ("catgrey", 3, {"fur": "b8b4b0", "spot": "6a6668"}), ("dog", 5, {"dog": 1, "fur": "e0a45c", "spot": "f4e2c0"}), ("dogwhite", 6, {"dog": 1, "fur": "f6f0e4", "spot": "e4d2b0"})) for p in ("body", "head", "leg", "tail")},
    # in the houses
    "irori": ("irori", {}), "lowtable": ("lowtable", {}), "lowtable_dark": ("lowtable", {"color": "3a2a30"}), "zabuton_blue": ("zabuton", {}), "zabuton_red": ("zabuton", {"color": "b8402c"}), "zabuton_green": ("zabuton", {"color": "4a8a52"}), "zabuton_gold": ("zabuton", {"color": "d08a2c"}), "zabuton_violet": ("zabuton", {"color": "744c9c"}),
    "byobu_gold": ("byobu", {}), "byobu_waves": ("byobu", {"picture": 1}), "futon_blue": ("futon", {}), "futon_red": ("futon", {"color": "b8402c"}), "futon_green": ("futon", {"color": "3f7f52"}), "futon_rolled": ("futon", {"rolled": 1, "color": "744c9c"}),
    "altar": ("altar", {}), "loom": ("loom", {}), "loom_red": ("loom", {"color": "c23c2c"}), "tansu": ("tansu", {}), "tansu_dark": ("tansu", {"color": "7a4026", "top": 0}), "crockery": ("crockery", {}), "crockery_b": ("crockery", {"seed": 4, "goods": 1}), "desk": ("desk", {}), "andon": ("andon", {}),
    "tokonoma_blue": ("tokonoma", {}), "tokonoma_red": ("tokonoma", {"color": "a83c30", "seed": 3, "bloom": "fbf0ea"}), "tokonoma_green": ("tokonoma", {"color": "3f7f52", "seed": 5, "bloom": "f0c040"}), "toys": ("toys", {}),
    "petal_pink": ("petal", {}), "petal_white": ("petal", {"color": "fbe6ea"}), "leaf_red": ("petal", {"length": 6.4, "width": 3.6, "color": "d2502c"}), "leaf_gold": ("petal", {"length": 6.4, "width": 3.2, "color": "eeb03c"}),
    "cat_sit": ("cat", {"part": "body", "sit": 1, "seed": 1}), "catgrey_sit": ("cat", {"part": "body", "sit": 1, "seed": 3, "fur": "b8b4b0", "spot": "6a6668"}),
    **{f"{n}_{p}": ("hen", {"part": p, **kw}) for n, kw in (("hen", {}), ("cock", {"fur": "c8642c", "tail": "1f5a4a"})) for p in ("body", "head", "leg")},
}
MATERIAL = """	{
		name = "%s"
		tec = "pbr.basic"
		mtype = 0
		basecol = 0xffffffff
		rough = 1.000000
		metal = 1.000000
		mparam = 0xff%02x0000
		texmap = 0x02030400
		texture0 = "%s_color_srgb.png"
		texture1 = "%s_normal.png"
		texture2 = "%s_shine.png"
	}
"""


def pm(model, surfaces, bounds):
    rows = [("town_thing", 0), ("lantern_light", 26)][:surfaces]
    body = "".join(MATERIAL % (n, g, TEX, TEX, TEX) for n, g in rows)
    return f'///  Forged by tools/town_forge.py (C++).\n/// \nreturn {{\nmodeldata = "{model}"\nbnd = [{bounds}]\n\nmaterial = [\n{body}]\n}}\n'


def smoke():
    """A soft puff for the hearths (white, only its cover varies)."""
    import numpy as np
    from PIL import Image
    y, x = (np.mgrid[0:128, 0:128] + .5) / 64 - 1
    rng, a = np.random.default_rng(7), np.zeros((128, 128))
    for _ in range(26):
        u, r = rng.uniform(0, 2 * np.pi), rng.uniform(0, .5)
        a += np.exp(-((x - r * np.cos(u)) ** 2 + (y - r * np.sin(u)) ** 2) / rng.uniform(.02, .07)) * rng.uniform(.25, .6)
    a = np.clip(a, 0, 1) * np.clip(1.5 - 1.6 * np.hypot(x, y), 0, 1)
    p = np.full((128, 128, 4), 255, np.uint8)
    p[..., 3] = (a * 255).astype(np.uint8)
    Image.fromarray(p).save(OUT / "smoke.png")


def main(words):
    exe = str(HERE / "cpp/bin/town_forge.exe")
    (OUT / "tex").mkdir(parents=True, exist_ok=True)
    if "paint" in words or not (OUT / "tex/town_color_srgb.png").exists():
        subprocess.run([exe, "paint", str(OUT / "tex")], check=True)
        words = [w for w in words if w != "paint"]
    smoke()
    jobs = OUT.parents[2] / "town_things.txt"
    todo = {n: (k, dict(v, bone="weapon") if n in HELD else v) for n, (k, v) in {**HELD, **WORLD}.items() if not words or any(w in n for w in words)}
    jobs.write_text("\n".join("\t".join([str(OUT / (n + ".mdl")), k] + [f"{a}={b}" for a, b in v.items()]) for n, (k, v) in todo.items()) + "\n", encoding="utf8")
    r = subprocess.run([exe, str(jobs)], capture_output=True, text=True)
    tris = 0
    for row in r.stdout.splitlines():
        c = row.split("\t")
        if len(c) < 4:
            print(row)
            continue
        f = Path(c[0])
        tris += int(c[1])
        bounds = "0.0,52.5,0.0,125.0,112.5,125.0" if f.stem in HELD else c[3]
        f.with_suffix(".pm").write_text(pm(f.name, int(c[2]), bounds), encoding="utf8", newline="\n")
        print(f"{f.stem}:{c[1]}", end=" ")
    print("\n", len(todo), "things,", tris, "triangles", r.stderr)


if __name__ == "__main__":
    main(sys.argv[1:])
