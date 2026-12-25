"""Render dance cards from the game's 3D cast. Build uji_head, judge_fit and model_view before running."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import human_fit as hf

# Framing in rig units. Use the sewn kamishimo for Yasurugi.
CAST = {"yakamo": 30, "takakana": 33, "kurako": 34, "sanae": 32, "uji": 39, "yasurugi": 32}


def build(out, exe):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as scratch:
        def put(key, data):
            f = Path(scratch) / key
            f.parent.mkdir(exist_ok=True, parents=True)
            f.write_bytes(data)

        for name, height in CAST.items():
            paths = []
            head = skin = None
            for part in hf.game_person("side_" + name):
                if name == "uji" and part["role"] not in ("face", "body", "outfit"):
                    continue  # Unhelmeted at court.
                stem = "resource/" + part["path"]
                pm = hf.read(stem + ".pm").decode()
                directory = stem[:stem.rindex("/") + 1]
                mdl = directory + re.search(r'modeldata = "([^"]+)"', pm)[1]
                if part["texture"]:
                    pm = re.sub('texture0 = .*', 'texture0 = "/' + part["texture"] + '"', pm, count=1)
                if part["role"] == "face":
                    head = mdl
                    if name != "uji":
                        assert skin
                        pm = pm[:pm.rindex("]")] + skin + "\n]\n}\n"
                if part["role"] == "body":
                    skin = re.findall(r'\{[^{}]*\}', pm[pm.index("material"):])[2]
                if part.get("cloth"):
                    fabrics = hf.table("native_tailoring/index.json")["cloths"]
                    maps = []
                    for path in part["cloth"]:
                        normal, shine = fabrics[Path(path).name.removesuffix("_srgb.png")]
                        maps.extend([path, directory + "cloth/" + normal + "_n.png",
                                     directory + "cloth/" + shine + "_s.png"])
                    textures = iter(maps)
                    pm = re.sub(r'(texture[012] = ).*', lambda m: m[1] + '"/' + next(textures) + '"', pm, count=6)
                data = hf.read(mdl)
                if part.get("under"):
                    data = hf.Mesh(data).under(hf.read(part["under"])).data
                put(mdl, data)
                if part["role"] == "body" and name != "uji":
                    put("body.mdl", data)
                    subprocess.run([Path(exe).with_name("judge_fit.exe"), name, "body", "0",
                                    Path(scratch) / "body.mdl", Path(scratch) / mdl], check=True)
                put(stem + ".pm", pm.encode())
                for path in re.findall('texture[012] = "([^"]+)"', pm):
                    resource = path[1:] if path[0] == "/" else directory + path
                    put(resource, hf.read(resource))
                paths.append(stem + ".pm")
            assert head is not None
            put("head.mdl", (Path(scratch) / head).read_bytes())
            for mood, suffix in [(0, "neutral"), (1, "pleased"), (-1, "disappointed")]:
                if name == "uji":
                    subprocess.run([Path(exe).with_name("uji_head.exe"), Path(scratch) / head,
                                    "court", str(mood)], check=True)
                else:
                    subprocess.run([Path(exe).with_name("judge_fit.exe"), name, "face", str(mood),
                                    Path(scratch) / "head.mdl", Path(scratch) / head], check=True)
                subprocess.run([exe, out / f"{name}_{suffix}.png", "224", "260", "-8", "0",
                                f"{height},{-.1 if name in ('kurako', 'sanae') else -1},{103 if name == 'uji' else 104}", scratch, "--transparent", *paths], check=True)


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else hf.PROJECT / "resource/efx/dance",
          sys.argv[2] if len(sys.argv) > 2 else hf.HERE / "cpp/bin/model_view.exe")
