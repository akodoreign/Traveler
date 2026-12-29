"""Which surfaces of the scenery wear a picture stretched over more than nine metres (soft from close up)? They get the fine grounds of the shader
pbr.ground (system/shader/pbr.skfx).  -> plugin/rokugan/RokuganGroundData.sk; run it again after ground models were remade.
    venv/Scripts/python -X utf8 -E tools/ground_faces.py"""
from concurrent.futures import ProcessPoolExecutor
import io
from pathlib import Path
import re

import numpy as np
from PIL import Image

import human_fit as hf
import surface_forge as sf

OUT = Path(__file__).resolve().parent.parent / "_tools/rpgcobo-tool/project/plugin/rokugan/RokuganGroundData.sk"
NOT = r"water|surf|swell|tide|current|_bay|_sea|foam|ice|river|night|sky|mist|cloud|glow|light_|_light|panorama|backdrop|horizon|wave|lava|calm|storm|inshore_blue|roll_"


def one(x):
    text, found = hf.read(x).decode("utf8", "replace"), []
    model = re.search(r'modeldata = "([^"]+)"', text)
    if not model or not hf.exists(sf.FOLDER + model[1]):
        return x, found
    m = hf.Mesh(hf.read(sf.FOLDER + model[1]))
    if 4 not in m.stream or np.asarray(m.stream[4]).dtype.kind == "u":
        return x, found
    p, uv = np.asarray(m.stream[0], float), np.asarray(m.stream[4]).astype(float)
    for i, (b, f) in enumerate(zip(re.findall(r"  \{\n(.*?)\n  \}", text, re.S), m.faces)):
        t, f = re.search(r'texture0 = "([^"]+)"', b), np.asarray(f)
        if not t or not len(f) or 'tec = "pbr.basic' not in b or "blend" in b or "alphatest" in b or re.search(NOT, t[1]) or not hf.exists(sf.FOLDER + t[1]):
            continue
        area = np.linalg.norm(np.cross(p[f[:, 1]] - p[f[:, 0]], p[f[:, 2]] - p[f[:, 0]]), axis=1).sum()
        a, c = uv[f[:, 1]] - uv[f[:, 0]], uv[f[:, 2]] - uv[f[:, 0]]
        flat = np.abs(a[:, 0] * c[:, 1] - a[:, 1] * c[:, 0]).sum()
        if area / 2 < 25 or flat <= 0:
            continue
        metres = (area / flat) ** .5
        size = max(Image.open(io.BytesIO(hf.read(sf.FOLDER + t[1]))).size)
        if metres > 9 and metres / size > .012:
            found.append(i)
    return x, found


def inherit_seams(rows):
    """A narrow fill shares the close-up shader of its adjoining floor.

    The seam alone falls below the 25 m2 cutoff, but each triangle was
    placed with the same surface material and UVs as the parent ground.
    """
    from field_paving import SURFACES
    def slots(name):
        return re.findall(r'name = "([^"]+)"',hf.read(sf.FOLDER+name).decode("utf8"))
    for mid,(terrain,*_) in SURFACES.items():
        parent, seam = terrain+".pm", "field_seams_"+mid.lower()+".pm"
        fields = slots(parent)
        active = {fields[i] for i in rows.get(parent,[])}
        faces = [i for i,material in enumerate(slots(seam)) if material in active]
        if faces:
            rows[seam] = faces
        else:
            rows.pop(seam,None)


if __name__ == "__main__":
    rows = {}
    with ProcessPoolExecutor(7) as pool:
        for x, found in pool.map(one, sf.everything(".pm"), chunksize=20):
            if found:
                rows[x.rsplit("/", 1)[1]] = found
    inherit_seams(rows)
    OUT.write_text("//\twritten by tools/ground_faces.py: the surfaces that wear a picture stretched over a whole map (model file: which of its surfaces)\n"
                   "::Rokugan.GROUND_FACES <- {\n" + "".join(f'\t["{k}"] = [{", ".join(map(str, v))}],\n' for k, v in sorted(rows.items())) + "};\n", encoding="utf8", newline="\n")
    print(len(rows), "models,", sum(map(len, rows.values())), "surfaces")
