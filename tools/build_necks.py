"""Build the replacement necks from clean pre-v186 donors in a separate folder.
Run tools/cpp/build.bat and python tools/build_necks.py OUTPUT_DIRECTORY.
Only install matching .mdl / .pm pairs together. Run judge_portraits.py afterward.
"""
import io
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

import human_fit as hf

SOURCE = "fe084ebf580bff2d52102b1cf9a9245031b0f887"
PORTRAITS = "eriko yakamo tessai tatanko yuko yasurugi takakana kurako sanae".split()
SKINS = "kage_ch3 yoritomo akuja uona dojipoet shinobu charmseller".split()


def build(output, binaries):
    root = hf.HERE.parent
    resource = hf.PROJECT.relative_to(root).as_posix() + "/resource/native_human/"
    output.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for name in PORTRAITS + SKINS:
            key = "side_" + name
            face = key + "_portrait_face"
            data = subprocess.check_output(["git", "show", SOURCE + ":" + resource + face + ".mdl"], cwd=root)
            original = hf.Mesh(data)
            body, materials = hf.mesh("native_human/" + key)
            (folder / (key + "_skin.mdl")).write_bytes(body.data)
            (folder / (face + ".mdl")).write_bytes(data)
            if name != "yakamo" and name not in SKINS:
                continue
            texture = hf.mesh("native_human/" + face)[1][0]["texture"]
            img = Image.open(io.BytesIO(hf.read(texture))).convert("RGB")
            if name in SKINS:
                img.thumbnail((1024, 1024))
            uv = original.stream[hf.UV]
            xy = uv.astype(float) / (65535 if uv.dtype.kind == "u" else 1)
            px = np.floor((xy % 1) * [img.width - 1, img.height - 1]).astype(int)
            samples = np.asarray(img)[px[:, 1], px[:, 0]]
            if name == "yakamo":
                # Keep the dark locks hanging across the sides of the old throat.
                hair = (samples[:, 0] < 96) & (original.points[:, 1] > 99.55)
                hair.astype("u1").tofile(folder / (key + ".hair"))
            else:
                color = materials[2]["color"]
                base = np.array([color >> s & 255 for s in (24, 16, 8)], float) / 255
                shade = np.clip((samples / 255.) ** 2.2 / base, .12, 1.)
                shade.astype("<f4").tofile(folder / (key + ".rgb"))
                (output / (face + ".pm")).write_bytes(hf.read("resource/native_human/" + face + ".pm"))
        for tool in ("neck_builder", "neck_skin"):
            subprocess.run([binaries / (tool + ".exe"), folder, output], check=True)


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else hf.HERE / "cpp/bin")
