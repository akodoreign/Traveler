"""Painted pictures at double size (tools/cpp/ink_scale.cpp), stored as WebP under their old names: the game looks at a file's content.

    venv/Scripts/python -X utf8 -E tools/ink_scale.py [bust|mapbg|efx/memory_faces|efx/memory_dark ...]     results: E:/TravelerStage/remaster/out/resource
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
RES = HERE.parent / "_tools/rpgcobo-tool/project/resource"
WORK = Path("E:/TravelerStage/remaster")
SETS = {"bust": (1.0, 900, 91), "mapbg": (.6, 1000, 90), "efx/memory_faces": (.8, 300, 90), "efx/memory_dark": (.8, 300, 90)}   # ink, tall enough already, quality


def pack(job):
    src, big, out, quality = job
    if not big.exists():
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.open(big).save(out, format="WEBP", quality=quality, method=5)
    big.unlink()
    return out.stat().st_size


def main():
    jobs, lines = [], []
    for name in sys.argv[1:] or SETS:
        ink, enough, quality = SETS[name]
        for f in sorted((RES / name).rglob("*")):
            if f.suffix not in (".png", ".webp"):
                continue
            rel = f.relative_to(RES)
            kept = WORK / "ink_in" / rel                                    # the picture as it was before any of this
            if not kept.exists():
                kept.parent.mkdir(parents=True, exist_ok=True)
                kept.write_bytes(f.read_bytes())
            big = WORK / "ink_tmp" / ("_".join(rel.parts) + ".png")
            big.parent.mkdir(parents=True, exist_ok=True)
            jobs.append((kept, big, WORK / "out/resource" / rel, quality))
            lines.append(f"{kept}\t{big}\t2\t{ink}\t{enough}".replace("\\", "/"))
    size = 0
    for i in range(0, len(jobs), 60):
        (WORK / "ink_jobs.txt").write_text("\n".join(lines[i:i + 60]) + "\n", encoding="utf8")
        r = subprocess.run([HERE / "cpp/bin/ink_scale.exe", WORK / "ink_jobs.txt", "5"], capture_output=True, text=True)
        if "FAILED" in r.stdout:
            print([x for x in r.stdout.splitlines() if "FAILED" in x][:3])
        with ThreadPoolExecutor(5) as pool:
            size += sum(pool.map(pack, jobs[i:i + 60]))
    print(len(jobs), "pictures,", round(size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
