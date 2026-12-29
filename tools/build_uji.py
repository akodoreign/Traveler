"""Rebuild Uji with tools/cpp/build.bat, then python tools/build_uji.py.
Uses the game's shared skeleton, movement clips and checked-in material definitions.
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import body_trim
import human_fit as hf
import judge_portraits


# Draw the suit over Uji's own body, including the new throat, with the
# same tailor, robe folds, binding and clearance tests as the other clans.
def weave(bin_dir, body, folder, suit):
    import armoury
    import loom
    recipe = " | ".join([
        armoury.under(wide=.85, bag=1.3, collars=3, full=2.1),
        armoury.legs("#233854", "#c0d6e1"),
        "suneate style=1 splints=7 rim=.22",
        "haidate rows=5 face=kozane rim=.23 lace=.32",
        "do rows=7 face=kozane breast=79.5 breastface=hammered ridge=.67 lace=.36 border=2.2 "
        "bordface=carved bordpaint=metal rim=.24 strappaint=second strapface=carved stud=3.1 studr=.24",
        "kusazuri panels=8 rows=5 to=40 lace=.42 over=.29 rim=.24 scallop=.55 flare=.54",
        "sash from=61 to=65 cloth=1",
        "bow style=3 ends=13",
        "kote style=1 splints=7 rim=.24",
        "sode rows=7 half=5.4 to=72 curve=.095 narrow=.69 spread=1.4 lace=.36 first=carved firstpaint=metal "
        "sugake=2.9 over=.30 flare=.54 rim=.26 bulge=.19",
        "gorget rows=3 inner=4.55 outer=9.3 face=hammered lace=.29 rim=.25",
        "agemaki size=1.14",
        "crest breast=5.8 breasty=82 breastz=0 back=0",
    ])
    with tempfile.TemporaryDirectory() as tmp:
        jobs = Path(tmp) / "uji.txt"
        jobs.write_text(suit + " " + recipe + "\n", encoding="utf8", newline="\n")
        subprocess.run([bin_dir / "loom.exe", "wear", jobs, "1", folder, body], check=True)
    fabric = loom.cloths()
    silks = "".join(loom.MATERIAL % (kind, dye, *loom.relief(fabric[dye]))
                    for kind, dye in [("main", "crane_3"), ("second", "crane_2")])
    armor = armoury.materials(["345781", "88bdeb", "77ace3", "e0cd9c"])
    pm = loom.pm(suit, silks + loom.FIXED + armor.replace("cloth/armour_", "side_uji_plates_"))
    (folder / (suit + ".pm")).write_text(pm, newline="\n")
    (folder / (suit + "_decal.pm")).write_text(loom.pm(suit + "_decal", loom.CREST), newline="\n")


def build(bin_dir):
    human = hf.PROJECT / "resource/native_human"
    armor = hf.PROJECT / "resource/native_tailoring"
    stem = "side_uji_guard_body"
    suit = "side_uji_iron_crane"
    face = "side_uji_iron_portrait_face"
    subprocess.run([bin_dir / "uji_head.exe", human / (face + ".mdl"), "field", "0"], check=True)
    subprocess.run([bin_dir / "uji_armor.exe", human], check=True)
    subprocess.run([bin_dir / "smith_uji.exe", armor], check=True)
    weave(bin_dir, human / (stem + ".mdl"), armor, suit)
    # The new neck changes the vertex IDs. Never share shared_male's trim indices.
    with tempfile.TemporaryDirectory() as folder:
        jobs, poses = Path(folder) / "jobs.txt", Path(folder) / "calm.bin"
        body_trim.write_poses(poses)
        mask = human / "under" / f"{suit}~{stem}.tri"
        inputs = [armor / (suit + ".mdl"), human / (stem + ".mdl"), mask, "-"]
        jobs.write_text("\t".join(map(str, inputs)) + "\n", encoding="utf8", newline="\n")
        subprocess.run([bin_dir / "body_trim.exe", poses, jobs, "1"], check=True)
        hf.mesh("native_human/" + stem)[0].under(mask.read_bytes())
    index = human / "under/index.json"
    skins = json.loads(index.read_bytes())
    skins[stem] = stem
    index.write_text(json.dumps(skins, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf8")
    judge_portraits.build(hf.PROJECT / "resource/efx/dance", bin_dir / "model_view.exe")


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else hf.HERE / "cpp/bin")
