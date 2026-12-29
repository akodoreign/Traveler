"""Sayo's Concoct with the Herbalist's Robe on: every kind of brew in a real fight, or the lists on the screen.
    python tools/test_concoct.py [ui]      -> _art/preview/concoct/"""
from pathlib import Path
import subprocess
import sys
import time

import engine_lock
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parent.parent
tool, out = root / "_tools/rpgcobo-tool", root / "_art/preview/concoct"
out.mkdir(parents=True, exist_ok=True)
ui = "ui" in sys.argv
shots = tool / "tmp/rt_shot"
shots.mkdir(parents=True, exist_ok=True)
for f in shots.glob("bot_brew_*.raw"):
    f.unlink()
bot = "evalf,../../tools/test_concoct.sk"
log = out / ("engine_ui.log" if ui else "engine.log")
args = [str(tool / "rpgcobo.exe"), "-testplay", "-battle", "M001", "14", "-debuglv", "40", "-rt",
        "lead P107;equip P107+3+A219;party P100,P103;%sbot %s" % ("brewui;" if ui else "", bot)]
with log.open("w") as fh:
    engine_lock.wait_free()
    proc = engine_lock.launch(args, cwd=tool, stdout=fh, stderr=subprocess.STDOUT)
    try:
        end = time.monotonic() + (75 if ui else 100)
        while proc.poll() is None and time.monotonic() < end and not any(k in log.read_text(errors="replace") for k in ("BREW UI DONE" if ui else "BREW COMPLETE",)):
            time.sleep(.5)
        time.sleep(1.5)
    finally:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/F"], capture_output=True)
for line in log.read_text(errors="replace").splitlines():
    if any(k in line for k in ("BREW", "Concoct", "Remedy", "xception", "threw", "ERROR", "line=", "BOT finished")) and "id=16" not in line:
        print(line[:420])
pics = []
for raw in sorted(shots.glob("bot_brew_*.raw")):
    b = raw.read_bytes()
    w, h = int.from_bytes(b[:4], "little"), int.from_bytes(b[4:8], "little")
    if w:
        pics.append(Image.fromarray(np.frombuffer(b[8:8 + w * h * 4], np.uint8).reshape(h, w, 4)[..., :3].copy()).resize((640, 360)))
if pics:
    s = Image.new("RGB", (1920, 360 * ((len(pics) + 2) // 3)))
    for i, p in enumerate(pics):
        s.paste(p, (i % 3 * 640, i // 3 * 360))
    s.save(out / "ui.png")
    print("pictures", len(pics))
