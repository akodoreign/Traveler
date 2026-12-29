"""Bake the visible tidal crossing and its materials to the given environment folder.

Build tidal_shore.cpp with tools/cpp/build.bat first. The input is the v185
crossing. Its sand, wet sand and stone slots are preserved. The newly generated
geometry is independent of the old meshes and this script is idempotent.
"""
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
import human_fit as hf

HERE = Path(__file__).resolve().parent
ENV = "resource/native_environment/"
PAINT = """  {
    name = "tidal_details"
    tec = "pbr.basic"
    mtype = 0
    basecol = 0xffffffff
    rough = 0.82
    metal = 0.0
    mparam = 0xff000000
    texmap = 0
    texture0 = null
    texture1 = null
    texture2 = null
  }"""


def source(m):
    return hf.read(ENV + m + ".pm").decode("utf8").replace("\r\n", "\n")


def materials(m):
    return re.findall(r"  \{\n.*?\n  \}", source(m), re.S)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    slots = materials("m212_landbridge")[:3] + [PAINT]
    assert len(slots) == 4
    subprocess.run([HERE / "cpp/bin/tidal_shore.exe", out], check=True)
    for tide in ("m212", "m236"):
        for water in (False, True):
            name = tide + "_landbridge" + ("_water" if water else "")
            model = hf.Mesh((out / (name + ".mdl")).read_bytes())
            low, high = model.points.min(0), model.points.max(0)
            bounds = np.r_[(low + high) / 2, (high - low) / 2 + .02]
            ss = materials(name) if water else slots
            assert len(ss) == len(model.faces)
            text = 'return {\nmodeldata = "' + name + '.mdl"\nbnd = [' + ", ".join(f"{x:.4f}" for x in bounds)
            text += "]\nmaterial = [\n" + "\n".join(ss) + "\n]\n}\n"
            (out / (name + ".pm")).write_text(text, encoding="utf8", newline="\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
