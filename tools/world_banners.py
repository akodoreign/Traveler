"""The crab standard that flies over the Kaiu Wall (M100, M101): its models were there, its picture never was. Woven silk (tools/svg/world/
kaiu_standard.svg, drawn by tools/cpp/svg_forge.cpp), threads from the surface forge, the crest of tools/cpp/photo_crests.cpp.
    venv/Scripts/python -X utf8 -E tools/world_banners.py"""
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
TEX = Path("E:/TravelerStage/remaster/out/resource/native_environment/tex")
PHOTO = HERE.parent / "_tools/rpgcobo-tool/project/resource/efx/photo"
W, H = 640, 1344
SVG = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">
<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1c3f86"/><stop offset="0.55" stop-color="#15306c"/><stop offset="1" stop-color="#0d2050"/></linearGradient></defs>
<rect width="{W}" height="{H}" fill="url(#g)"/>
<rect x="0" y="0" width="{W}" height="96" fill="#a61f24"/><rect x="0" y="96" width="{W}" height="12" fill="#d9b25a"/>
<rect x="0" y="{H-190}" width="{W}" height="190" fill="#a61f24"/><rect x="0" y="{H-202}" width="{W}" height="12" fill="#d9b25a"/>
<rect x="22" y="22" width="{W-44}" height="{H-44}" fill="none" stroke="#d9b25a" stroke-width="6"/>
{"".join(f'<circle cx="{60 + i * 65}" cy="58" r="13" fill="#d9b25a"/>' for i in range(9))}
{"".join(f'<path d="M {20 + i * 75} {H-60} q 37 -62 75 0 z" fill="none" stroke="#d9b25a" stroke-width="7"/><path d="M {38 + i * 75} {H-60} q 19 -34 39 0 z" fill="#d9b25a"/>' for i in range(8))}
</svg>"""

svg = HERE / "svg/world/kaiu_standard.svg"
svg.parent.mkdir(parents=True, exist_ok=True)
svg.write_text(SVG, encoding="utf8", newline="\n")
tmp = Path("E:/TravelerStage/remaster/standard.png")
subprocess.run([HERE / "cpp/bin/svg_forge.exe", "png", svg, tmp, str(W), str(H)], check=True)
im = Image.open(tmp).convert("RGBA")
mon = Image.open(PHOTO / "mon_crab.png").convert("RGBA").resize((500, 500), Image.LANCZOS)
im.alpha_composite(mon, ((W - 500) // 2, 390))
thread = np.asarray(Image.open(TEX / "hida_indigo.png").convert("L").resize((512, 512))).astype(float)
thread = np.tile(thread / thread.mean(), (3, 2))[:H, :W, None]
out = np.asarray(im.convert("RGB")).astype(float) * (1 + (thread - 1) * .5)
Image.fromarray(out.clip(0, 255).astype("uint8")).save(TEX / "m101_kaiu_crab_standard.png", format="WEBP", quality=93)
tmp.unlink()
