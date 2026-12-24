"""Shizue's wrestling on monsters' own models, filmed (RokuganMawashi.sk mawashiThrow).
    python tools/test_throw.py TROOP MOVE[,MOVE...]     TROOP = index of M001's fights: 14 a troll, 21 Oni no Kommei, 22 a goblin rider
MOVE: hug kick swing index bomb sweep splash elbow, void_ (the suplex) void_elbow void_splash.  -> _art/preview/throw/"""
from pathlib import Path
import subprocess
import sys
import time

import engine_lock
import numpy as np
from PIL import Image

root = Path(__file__).resolve().parent.parent
tool, out = root / "_tools/rpgcobo-tool", root / "_art/preview/throw"
out.mkdir(parents=True, exist_ok=True)
troop, moves = sys.argv[1], sys.argv[2]
shots = tool / "tmp/rt_shot"
shots.mkdir(parents=True, exist_ok=True)
for f in shots.glob("bot_throw_*.raw"):
    f.unlink()
log = out / ("engine_%s.log" % troop)
args = [str(tool / "rpgcobo.exe"), "-testplay", "-battle", "M001", troop, "-debuglv", "40", "-rt",      # (the engine keeps 13 arguments: packed)
        "lead P103;equip P103+0+W106,P103+3+A218;shotthrow;throw %s;bot evalf,../../tools/test_throw.sk" % moves]
with log.open("w") as fh:
    engine_lock.wait_free()
    proc = engine_lock.launch(args, cwd=tool, stdout=fh, stderr=subprocess.STDOUT)
    try:
        end = time.monotonic() + 35 + 13 * len(moves.split(","))
        while proc.poll() is None and time.monotonic() < end and not any(k in log.read_text(errors="replace") for k in ("THROW COMPLETE", "Exception in thread")):
            time.sleep(.5)
        time.sleep(1.5)
    finally:
        subprocess.run(["taskkill", "/PID", str(proc.pid), "/F"], capture_output=True)
for line in log.read_text(errors="replace").splitlines():
    if any(k in line for k in ("THROW", "MAWASHI", "xception in", "threw", "ERROR", "line=")):
        print(line[:200])
for mv in moves.split(","):
    pics = []
    for raw in sorted(shots.glob("bot_throw_%s_[0-9]*.raw" % mv)):
        b = raw.read_bytes()
        w, h = int.from_bytes(b[:4], "little"), int.from_bytes(b[4:8], "little")
        if w:
            pics.append(Image.fromarray(np.frombuffer(b[8:8 + w * h * 4], np.uint8).reshape(h, w, 4)[..., :3].copy()).resize((480, 270)))
    if pics:
        s = Image.new("RGB", (480 * 4, 270 * ((len(pics) + 3) // 4)))
        for i, p in enumerate(pics):
            s.paste(p, (i % 4 * 480, i // 4 * 270))
        s.save(out / ("%s_%s.png" % (troop, mv)))
        print("film", out / ("%s_%s.png" % (troop, mv)), len(pics))
