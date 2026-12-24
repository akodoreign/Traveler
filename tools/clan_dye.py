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
    for k, pal in enumerate(folk_dyes.ronin_variants(NATIVE_CLANS["ronin"])):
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
        for clan in CLANS:
            if hf.exists(f"{TEX}{clan}/{key}.png"):
                (out / clan).mkdir(exist_ok=True)
                lines.append("\t".join(["dye", str(out / clan / f"{key}.png"),
                                        ";".join(",".join(map(str, c)) for c in NATIVE_CLANS[clan])]))
        for file, palette in commoners(key):
            if hf.exists(TEX + file):
                (out / file).parent.mkdir(exist_ok=True)
                lines.append("\t".join(["dye", str(out / file), ";".join(",".join(f"{v:.0f}" for v in c) for c in palette),
                                        "plain"]))
    (WORK / "dye_jobs.txt").write_text("\n".join(lines), encoding="utf8")
    r = subprocess.run([str(HERE / "cpp/bin/clan_dye.exe"), str(WORK / "dye_jobs.txt")], capture_output=True, text=True)
    shine(seen)
    print(r.stdout.replace(str(WORK / "in"), "")[-6000:])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(set(sys.argv[1:])))
