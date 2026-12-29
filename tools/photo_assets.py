"""Photo mode's own files (C++: tools/cpp/photo_crests.cpp, photo_arms.cpp): the crests of the lacquer border and the arms of the
bodies. Run again after the bodies of the people change (tools/body_trim.py).
    python -X utf8 -E tools/photo_assets.py     results -> remaster/out/resource/efx/photo/
"""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

WORK = Path("E:/TravelerStage/remaster/out")
OUT = WORK / "resource/efx/photo"


def newest(name):
    return (WORK / name).read_bytes() if (WORK / name).exists() else hf.read(name)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run([HERE / "cpp/bin/photo_crests.exe", OUT], check=True)
    bodies = sorted(set(json.loads(newest("resource/native_human/under/index.json")).values()))
    with tempfile.TemporaryDirectory() as folder:
        for body in bodies:
            model = Path(folder) / (body + ".mdl")
            model.write_bytes(newest(f"resource/native_human/{body}.mdl"))
            subprocess.run([HERE / "cpp/bin/photo_arms.exe", model, OUT / f"arm_{body}.tri"], check=True)


if __name__ == "__main__":
    main()
