"""Dye every tailored outfit for the clans with the C++ tool tools/cpp/clan_dye.cpp: gold stays gold, leather leather.
python -E tools/clan_dye.py [A108 ...]     -> E:/TravelerStage/remaster/tex/... (pictures as they go into resource/)
The clans' colours are gear_palette.NATIVE_CLANS."""
from pathlib import Path
import json
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402
import gen_commoner_dyes as folk_dyes  # noqa: E402
from gear_palette import NATIVE_CLANS  # noqa: E402

WORK = Path("E:/TravelerStage/remaster")
TEX = "resource/native_tailoring/tex/"
CLANS = ("crab", "crane", "dragon", "lion", "mantis", "phoenix", "scorpion", "unicorn", "imperial")
# Each clan's own weave: tortoiseshell for the Crab, waves for the Crane and the Mantis, hemp leaf for the Lion ...
WEAVES = {"crab": "kikko:.45", "crane": "seigaiha:.5", "dragon": "shippo:.4", "lion": "asanoha:.45", "mantis": "seigaiha:.4",
          "phoenix": "asanoha:.4", "scorpion": "check:.3", "unicorn": "shippo:.4", "imperial": "komon:.55"}
# Wanderers, faded by the road (top, lower, accent, armor, lace): slate and rust, moss and ochre, rust and iron, tan and plum.
RONIN = (((74, 82, 98), (50, 42, 38), (146, 62, 40), (66, 58, 52), (156, 112, 60)),
         ((84, 92, 54), (62, 50, 38), (170, 128, 66), (74, 66, 48), (112, 50, 36)),
         ((140, 70, 42), (46, 45, 52), (182, 150, 98), (70, 62, 60), (62, 70, 90)),
         ((152, 122, 80), (72, 56, 70), (94, 110, 82), (90, 74, 58), (122, 40, 40)))
FOLK = ("hemp:.6", "stripe:.45", "hemp:.6", "komon:.4", "check:.3", "stripe:.35")


def source(name):
    """A picture as released, kept outside the project."""
    file = WORK / "in" / name
    if not file.exists():
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(hf.read(name))
    return file


def commoners(key):
    """(picture, palette) of the regional everyday robes, as gen_commoner_dyes names them."""
    for folk in ("peasant", "eta", "ronin"):
        yield f"{folk}/{key}.png", NATIVE_CLANS[folk]
    for k, pal in enumerate(RONIN):                                      # (given as seen: the pictures are linear light)
        pal = [[(v / 255) ** 2.2 * 255 for v in c] for c in pal]
        yield f"ronin/{key}_any_{k}.png", pal
    for region, dyes in folk_dyes.REGIONS.items():
        for k, pal in enumerate(folk_dyes.variants(dyes)):
            yield f"peasant/{key}_{region}_{k}.png", pal
        muted = [[a + (b - a) * .6 for a, b in zip(c, e)] for c, e in zip(folk_dyes.variants(dyes)[0], NATIVE_CLANS["eta"])]
        yield f"eta/{key}_{region}_0.png", muted


def shine(keys):
    """The outfits' .pm files name the shine map: red = roughness, green = metal (texmap 02 03)."""
    names = [n for n in hf.packs()[1] if n.startswith("resource/native_tailoring/") and n.endswith(".pm")]
    names += [p.relative_to(hf.PROJECT).as_posix() for p in (hf.PROJECT / "resource/native_tailoring").glob("*.pm")]
    for name in sorted(set(names)):
        text = source(name).read_bytes().decode("utf8")
        hit = re.search(r'texture0 = "tex/(A\d+)_color_srgb\.png"', text)
        if not hit or hit[1] not in keys or "texture2 = null" not in text:
            continue
        a = text.rindex("{", 0, hit.start())
        b = text.index("}", hit.end())
        block = text[a:b].replace("texture2 = null", f'texture2 = "tex/{hit[1]}_shine.png"')
        for field, value in (("rough", "1.000000"), ("metal", "1.000000"), ("texmap", "0x02030000")):
            block = re.sub(rf"(\s{field} = )[^\r\n]+", rf"\g<1>{value}", block)
        out = WORK / "out" / name
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes((text[:a] + block + text[b:]).encode("utf8"))


def main(only):
    items = json.loads(hf.read("resource/native_tailoring/index.json"))["items"]
    lines, seen = [], set()
    for rec in items.values():
        base = rec["mesh"]
        key = rec.get("palette") or base
        if not rec.get("dyed") or key in seen or not re.fullmatch(r"A\d+", key) or (only and key not in only):
            continue
        if not hf.exists(f"{TEX}{key}_color_srgb.png"):
            continue
        seen.add(key)
        normal = f"{TEX}{key}_normal.png"
        out = WORK / "out" / TEX
        out.mkdir(parents=True, exist_ok=True)
        lines.append("\t".join(["base", str(source(f"{TEX}{key}_color_srgb.png")),
                                str(source(normal)) if hf.exists(normal) else "-", str(out / f"{key}_shine.png"),
                                str(out / f"{key}_normal.png") if hf.exists(normal) else "-"]))
        lines.append("shape\t" + str(source(f"resource/native_tailoring/{base}.mdl")))
        for clan in CLANS:
            if hf.exists(f"{TEX}{clan}/{key}.png"):
                (out / clan).mkdir(exist_ok=True)
                lines.append("\t".join(["dye", str(out / clan / f"{key}.png"),
                                        ";".join(",".join(map(str, c)) for c in NATIVE_CLANS[clan]), "", WEAVES[clan]]))
        for file, palette in commoners(key):
            if hf.exists(TEX + file):
                (out / file).parent.mkdir(exist_ok=True)
                if re.fullmatch(r"\w+/A\d+\.png", file):                # an outfit without variants, or a place of no region
                    if file.startswith("ronin/"):
                        palette = RONIN[int(key[1:]) % 4]
                    palette = [[(v / 255) ** (2.2 if file.startswith("ronin/") else 1.8) * 255 for v in c] for c in palette]
                lines.append("\t".join(["dye", str(out / file), ";".join(",".join(f"{v:.1f}" for v in c) for c in palette),
                                        "plain", FOLK[sum(map(ord, file)) % len(FOLK)]]))
    (WORK / "dye_jobs.txt").write_text("\n".join(lines), encoding="utf8")
    r = subprocess.run([str(HERE / "cpp/bin/clan_dye.exe"), str(WORK / "dye_jobs.txt")], capture_output=True, text=True)
    shine(seen)
    print(r.stdout.replace(str(WORK / "in"), "")[-6000:])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:])))
