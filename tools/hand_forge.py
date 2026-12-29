"""Real hands for everybody (C++: tools/cpp/hand_forge.cpp).
    python -X utf8 -E tools/hand_forge.py      the bodies as released -> E:/TravelerStage/remaster/hand_in (once), results -> remaster/out
"""
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

WORK = Path("E:/TravelerStage/remaster")
DIR = "resource/native_human/"
BODIES = {  # model: (a .pm that uses it, width of the hands)
    "shared_male.mdl": 1.0, "shared_female.mdl": .88, "trav_rensei_body_hd.mdl": .96, "trav_gendo_body_hd.mdl": 1.08, "trav_mitsue_body_hd.mdl": .86,
    "trav_sayo_body_hd.mdl": .82, "side_yosai_body_hd.mdl": .94, "side_grandmother_soft_body.mdl": .86}


def main():
    bones = WORK / "bones.txt"
    bones.write_text("\n".join("%s %.5f %.5f %.5f" % (n, *m[3, :3]) for n, m in hf.bind().items()), encoding="utf8")
    texts = {n: hf.read(n).decode("utf8", "replace").replace("\r", "") for n in hf.packs()[1] if n.startswith(DIR) and n.endswith(".pm") and "_face" not in n}
    for name, width in BODIES.items():
        text = next((t for t in texts.values() if f'"{name}"' in t), None)
        if not text:
            print(name, "is used by nobody")
            continue
        surfaces = re.findall(r'name = "([^"]*)"', text[text.index("material"):])
        spot = next(i for i, s in enumerate(surfaces) if s.endswith("hands"))
        kept = WORK / "hand_in" / name
        if not kept.exists():
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_bytes(hf.read(DIR + name))
        out = WORK / "out" / DIR / name
        out.parent.mkdir(parents=True, exist_ok=True)
        r = subprocess.run([str(HERE / "cpp/bin/hand_forge.exe"), str(bones), str(kept), str(out), str(spot), str(width), ".2"], capture_output=True, text=True)
        print(r.stdout.strip(), r.stderr.strip())
        wrap = next((i for i, x in enumerate(surfaces) if x.endswith("wrap")), None)
        core = next((i for i, x in enumerate(surfaces) if x.endswith("core")), None)
        if wrap is None or core is None:
            print("  no wraps:", surfaces)
            continue
        old = hf.Mesh(kept.read_bytes())                                    # linen of real cloth instead of a patch of paint (tools/cpp/loom.cpp)
        chest = old.stream[hf.POSITION][old.faces[wrap].ravel()][:, 1].max() > 72
        r = subprocess.run([str(HERE / "cpp/bin/loom.exe"), "wraps", str(out), str(out), str(wrap), str(core), str(int(chest))], capture_output=True, text=True)
        print("  linen", "with a chest wrap:" if chest else ":", r.stdout.strip(), r.stderr.strip(), r.returncode or "")


if __name__ == "__main__":
    main()
