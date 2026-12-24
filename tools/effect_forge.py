"""Spells and special moves made of real matter instead of flat symbols, with tools/cpp/effect_forge.cpp.
python -X utf8 -E tools/effect_forge.py [ID ...]      ids like FX422 or S011; all without
    the old symbols are kept in E:/TravelerStage/remaster/effect_in and feed the simulation; pictures (.webp) and .ptd are written in place"""
import io
import json
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import human_fit as hf  # noqa: E402
from concurrent.futures import ThreadPoolExecutor  # noqa: E402

from PIL import Image  # noqa: E402

WORK, EFX, FRAMES = Path("E:/TravelerStage/remaster"), "resource/efx/rt/", 32
ELEMENT = {"Fire": "fire", "Water": "water", "Air": "air", "Earth": "earth", "Void": "void", "Jade": "jade", "shadow": "shade"}
MOTIF = {"thunder": "lightning", "poison": "shade", "heal": "light", "sleep": "shade", "summon": "void", "flash": "light", "cyclone": "air",
         "gust": "air", "spikes": "earth", "splash": "water", "wave": "water", "jade": "jade", "curse": "shade", "flame": "fire"}
CALM = {"heal", "shield", "aura", "mist", "sleep", "summon"}
TINT = {"fire": "1,.45,.1", "water": ".3,.7,1", "air": ".75,1,.95", "earth": ".75,.55,.3", "jade": ".3,.9,.55", "ice": ".7,.92,1", "lightning": ".6,.75,1",
        "void": ".6,.3,1", "shade": ".5,.25,.6", "steel": ".85,.92,1", "wood": ".5,.8,.25", "light": "1,.88,.5"}
TINTED = {"Water": ".5,.9,1", "Jade": ".4,1,.6", "Air": ".8,1,.95", "Fire": "1,.6,.25", "Earth": ".95,.75,.4", "Void": ".75,.5,1"}     # a heal keeps its element's colour

# the engine's own shapes, used by all plain hits, criticals and conditions
SHAPES = {"round": "circle2 circle4 circle_charge1 crescent1 glow_circle1 shockwave1 shockwave2 shockwave4 shockwave_smoke1 shockwave_smoke2 shockwave_smoke3 spiral1 flare1",
          "along": "rectangle1 sting1 swish_beat1 swish_beat2 swish_cut swish_blow1 thorn1 thorn2 thorn3 thorn4 wave_cylinder1",
          "soft": "square1 square3 smoke2 icemark1", "stone": "rock1 skull1_head skull1_jaw"}


def jobs():
    out = {}
    for x in json.loads((hf.PROJECT / "data/rt_spells.json").read_text(encoding="utf8")):
        matter = MOTIF.get(x["motif"]) or ELEMENT[x["elem"]]
        if matter == "shade" and x["elem"] == "Fire":
            matter = "fire"
        tint = TINTED[x["elem"]] if matter in ("light", "shade") else TINT[matter]
        out[x["fx"]] = (EFX + x["fx"], 8, matter, "calm" if x["motif"] in CALM else "burst", tint)
    for bank in ("spell", "school", "support"):
        for key, x in json.loads(hf.read(f"resource/native_chara/ability/{bank}-index.json")).items():
            name = EFX + "ability/" + (x.get("asset") or key)
            if hf.exists(name + ".ptd"):
                matter = ELEMENT.get(x["element"], x["element"])
                out[name.rsplit("/", 1)[1]] = (name, 1, matter, "strike" if x["phase"] == "attack" else "calm", TINT[matter])
    return out


def main():
    wanted = [a for a in sys.argv[1:] if not a.startswith("-")]
    lines, done = [], []
    for n, (key, (name, frames, matter, mood, tint)) in enumerate(sorted(jobs().items())):
        if wanted and key not in wanted:
            continue
        kept = WORK / "effect_in" / (name + ".png")
        if not kept.exists():
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_bytes(hf.read(name + ".png"))
            kept.with_suffix(".ptd").write_bytes(hf.read(name + ".ptd"))
        painted = WORK / "effect_out" / (name + ".png")
        painted.parent.mkdir(parents=True, exist_ok=True)
        lines.append(f"{kept}\t{painted}\t{frames}\t{matter}\t{mood}\t{tint}\t{n + 11}")
        done.append((name, frames, kept.with_suffix(".ptd")))
    for mood, names in SHAPES.items():
        for n, short in enumerate(names.split()):
            name = "resource/efx/tex/" + short
            if (wanted and short not in wanted) or not hf.exists(name + ".webp"):
                continue
            kept, painted = (WORK / where / (name + ".png") for where in ("effect_in", "effect_out"))
            for p in (kept, painted):
                p.parent.mkdir(parents=True, exist_ok=True)
            if not kept.exists():
                Image.open(io.BytesIO(hf.read(name + ".webp"))).convert("RGBA").save(kept)
            lines.append(f"{kept}\t{painted}\t1\tshape\t{mood}\t1,1,1\t{n + 5}")
            done.append((name, 0, None))
    if not wanted:                                           # sparks are round, not square
        name = "resource/efx/tex/"
        Image.open(io.BytesIO(hf.read(name + "glow2.webp"))).convert("RGBA").resize((128, 128), Image.LANCZOS).save(hf.PROJECT / (name + "square2.webp"), quality=92)
    listing = WORK / "effect_jobs.txt"
    listing.write_text("\n".join(lines) + "\n", encoding="utf8")
    if "--data" not in sys.argv:                           # --data: only the .ptd files again
        print(subprocess.run([HERE / "cpp/bin/effect_forge.exe", listing], capture_output=True, text=True).stdout.strip())
    def pack(name):                                          # small and still clean at the edges
        Image.open(WORK / "effect_out" / (name + ".png")).save(hf.PROJECT / (name + ".webp"), quality=86, alpha_quality=92, method=3)
        (hf.PROJECT / (name + ".png")).unlink(missing_ok=True)
    if "--data" not in sys.argv:
        with ThreadPoolExecutor(10) as pool:
            list(pool.map(pack, [d[0] for d in done]))
    for name, frames, kept in done:
        if not frames:
            continue
        text = kept.read_bytes().decode("utf8")
        if frames > 1:                                       # the picture plays its frames; the coloured squares and the plain glow go
            text = text.replace('"frame":[0,8]', f'"frame":[0,{FRAMES}]').replace("/resource/efx/tex/square2.webp", "/resource/efx/tex/glow1.webp")
            first, rest = text.split("\twith ParticleGroupData(){", 2)[1:]
            first = re.sub(r"blend = 5", "blend = 1", re.sub(r'\{"color":\[[^\]]*\],"classid":"ptcmod_color"\},?', "", first))
            text = text.split("\twith ParticleGroupData(){", 1)[0] + "\twith ParticleGroupData(){" + first + "\twith ParticleGroupData(){" + rest
            text = re.sub(r'(name = "(?:glow|sparks)"\s+enabled = )true', r"\1false", text)       # the pictures bring their own light
        else:
            text = re.sub(r"mod = \[.*?\]\s*\n(\s*)\}", lambda m: 'mod = [\r\n            {"classid":"ptcmod_texanime","frame":[0,%d]},\r\n        ]\r\n%s}' % (FRAMES, m[1]), text, count=1, flags=re.S)
        text = text.replace(f"/{name}.png", f"/{name}.webp")
        assert f'"frame":[0,{FRAMES}]' in text, name
        (hf.PROJECT / (name + ".ptd")).write_bytes(text.encode("utf8"))


if __name__ == "__main__":
    main()
