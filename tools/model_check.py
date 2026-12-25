"""Do all scenery models fit their materials (a surface without one stops whoever loads it), and are all their pictures there?
    venv/Scripts/python -X utf8 -E tools/model_check.py [FOLDER ...]      (default resource/native_environment)"""
from concurrent.futures import ProcessPoolExecutor
import re
import sys

import human_fit as hf


def one(x):
    folder, text, bad = x.rsplit("/", 1)[0] + "/", hf.read(x).decode("utf8", "replace"), []
    blocks, model = re.findall(r"  \{\n(.*?)\n  \}", text, re.S), re.search(r'modeldata = "([^"]+)"', text)
    if model and blocks:
        if not hf.exists(folder + model[1]):
            bad.append("no model " + model[1])
        else:
            n = len(hf.Mesh(hf.read(folder + model[1])).faces)
            if n > len(blocks):
                bad.append(f"{n} surfaces, {len(blocks)} materials")
    for t in set(re.findall(r'texture\d = "([^"]+)"', text)):
        path = t.lstrip("/") if t.startswith("/") else folder + t
        if not hf.exists(path):
            bad.append("no picture " + t)
    return x, bad


if __name__ == "__main__":
    names = set()
    for folder in sys.argv[1:] or ["resource/native_environment"]:
        names |= {x for x in hf.packs()[1] if x.startswith(folder) and x.endswith(".pm")} | {f"{folder}/{p.name}" for p in (hf.PROJECT / folder).glob("*.pm")}
    n = 0
    with ProcessPoolExecutor(7) as pool:
        for x, bad in pool.map(one, sorted(names), chunksize=20):
            if bad:
                n += 1
                print(x.rsplit("/", 1)[1], "|", "; ".join(bad)[:200])
    print(len(names), "models,", n, "with a fault")
