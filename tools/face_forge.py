"""All painted heads anew: hair without skin specks, strands with relief, wet eyes, smooth skin (tools/cpp/face_forge.cpp).

    venv/Scripts/python -X utf8 -E tools/face_forge.py [PATTERN ...]      results: E:/TravelerStage/remaster/out/resource/native_human

Every head whose picture is a painted one takes part; heads that share a picture (the same head cut for a hat) share the results.
"""
import io
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402

WORK, N = Path("E:/TravelerStage/remaster"), "resource/native_human/"


def source(name):
    """The head as it is in the packs, never one of our own results."""
    kept = WORK / "face_in" / name
    if not kept.exists():
        kept.parent.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(hf.read(N + name))
    return kept


def main():
    groups = {}
    loose = {N + p.name for p in (hf.PROJECT / N).glob("*face*.pm")}
    for n in sorted(set(hf.packs()[1]) | loose):
        m = re.fullmatch(N + r"([^/]*face[^/]*)\.pm", n)
        if not m:
            continue
        pm = source(m[1] + ".pm").read_text(encoding="utf8", errors="replace")
        pic, mdl = re.findall(r'texture0 = "(tex/[^"]+_srgb\.png)"', pm), re.findall(r'modeldata = "([^"]+)"', pm)
        kinds = len(re.findall(r"\bname = ", pm))
        if mdl and (kinds == 1 and len(pic) == 1 or kinds == 2 and len(pic) == 2 and "_hair_" in pic[1]):
            groups.setdefault(tuple(pic), []).append((m[1], pm, mdl[0]))
    jobs = []
    for pic, heads in sorted(groups.items()):
        if sys.argv[1:] and not any(p in h[0] for p in sys.argv[1:] for h in heads):
            continue
        heads.sort(key=lambda h: -source(h[2]).stat().st_size)
        out = WORK / "out" / N
        (out / "tex").mkdir(parents=True, exist_ok=True)
        models = []
        for name, pm, mdl in heads:
            blocks = re.split(r"(?=\t*\{\s*\n\t*name = )", pm)               # one block per surface
            for i, block in enumerate(blocks):
                t = re.search(r'texture0 = "(tex/[^"]+)_srgb\.png"', block)
                if t:
                    block = re.sub(r"texture1 = \S+", f'texture1 = "{t[1]}_n.png"', re.sub(r"texture2 = \S+", f'texture2 = "{t[1]}_s.png"', block))
                    blocks[i] = re.sub(r"rough = [\d.]+", "rough = 1.000000", re.sub(r"metal = [\d.]+", "metal = 1.000000", block.replace("texmap = 0x00000000", "texmap = 0x00020300")))
            (out / (name + ".pm")).write_text("".join(blocks), encoding="utf8", newline="\n")
            if mdl not in models:
                models.append(mdl)
        for i, one in enumerate(pic):
            stem = one[:-len("_srgb.png")]
            row = [(f"{i}!" if len(pic) == 2 else "") + str(source(one)), out / one, out / (stem + "_n.png"), out / (stem + "_s.png")]
            for mdl in models:
                row += [source(mdl), out / mdl]
            jobs.append("\t".join(str(x).replace("\\", "/") for x in row))
    (WORK / "face_jobs.txt").write_text("\n".join(jobs) + "\n", encoding="utf8")
    r = subprocess.run([HERE / "cpp/bin/face_forge.exe", WORK / "face_jobs.txt", "8"], capture_output=True, text=True)
    rows = r.stdout.splitlines()
    (WORK / "face_log.txt").write_text(r.stdout, encoding="utf8")
    print(r.stderr.strip(), "| hair found on", sum("hair yes" in x for x in rows), "| eyes on", sum("eyes yes" in x for x in rows))
    print("\n".join(x for x in rows if "FAILED" in x)[:1500])


if __name__ == "__main__":
    main()
