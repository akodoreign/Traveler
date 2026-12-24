"""Clan crests, drawn and laid on by tools/cpp/crests.cpp (build with tools/cpp/build.bat).

    python -X utf8 -E tools/crests.py          draws every clan's crest and lays the crests of all garments again

Everything goes to E:/TravelerStage/remaster/out like the other remastered files; look at it with `human_remaster.py try`.
One sheet a clan serves every garment (decal/<clan>/crest.png, crest_hard.png on armour: "hardCrests" in gear.json).
Run it after human_remaster.py run: the crests are cut from the remastered garments themselves.
"""
import json
import subprocess
from pathlib import Path

import gear_catalog as catalog
import human_fit as hf
from human_remaster import WORK

OPEN = ("side_yosai_A111_4k",)                     # jackets worn open over the bare chest: no crest there
HARD = ("lamellar", "plate", "jingasa", "guard", "scout", "kabuto", "legion", "iron", "jade")
EXE = Path(__file__).resolve().parent / "cpp/bin/crests.exe"


def main():
    gear, out = "resource/native_gear/", WORK / "out"
    subprocess.run([EXE, "draw", str(out / gear / "decal")], check=True)
    index = json.loads(hf.read(gear + "gear.json"))
    index["hardCrests"] = {item: True for item, slot in catalog.registry().items() if (catalog.BODY[item][0] if slot == "body"
                           else catalog.HEAD.get(item) or catalog.ACCESSORY.get(item)) in HARD}
    (out / gear / "gear.json").write_text(json.dumps(index, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    jobs = []
    for old in sorted((WORK / "in/resource").glob("native_*/*_decal*.mdl")):
        cloth = out / old.relative_to(WORK / "in").with_name(old.name.replace("_decal", ""))
        if cloth.exists():
            jobs.append(f"{cloth}\t{old}\t{out / old.relative_to(WORK / 'in')}"
                        + ("\tback" if cloth.stem in OPEN else ""))
        else:
            print("no garment for", old.name)
    (WORK / "crests.txt").write_text("\n".join(jobs), encoding="utf8")
    done = subprocess.run([EXE, "lay", str(WORK / "crests.txt")], capture_output=True, text=True, encoding="utf8")
    (WORK / "crests_report.txt").write_text(done.stdout, encoding="utf8")
    print(done.stderr.strip())
    return done.returncode


if __name__ == "__main__":
    raise SystemExit(main())
