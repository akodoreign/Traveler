"""Pictures of chosen people in the running game, side by side: does the headwear sit, do the sleeves follow?

    python tools/human_fit_game.py NAME "EP854,P103:A101+A102;side_hojiki,..." [--clips stand,walk,...] [--map M511 30 20]
; starts a new row, P103:A101+A102 is a traveler wearing those items. Pictures: _art/preview/bot/NAME/."""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine_lock  # noqa: E402
import playbot  # noqa: E402

SHOTS = {"stand": ("stand", 3.4), "raise": ("cast", 3.0), "walk": ("walk", 4.0), "back": ("stand", 0.3), "fight": ("fight", 3.8),
         "victory": ("victory", 0.3), "slash": ("slash1", 0.8), "clinch": ("sumai_clinch", 1.9), "clinchback": ("sumai_clinch", 0.7),
         "shove": ("sumai_shove", 2.4), "crouch": ("sumai_crouch", 0.8), "taunt": ("sumai_brag", 0.2)}
WAIT = {"shove": 420, "slash": 260, "victory": 900}


def option(args, name, count, default):
    if name not in args:
        return default
    i = args.index(name)
    value = args[i + 1:i + 1 + count]
    del args[i:i + 1 + count]
    return value


def main():
    args = sys.argv[1:]
    clips = option(args, "--clips", 1, ["stand,back,walk,fight,clinch"])[0].split(",")
    mid, x, z = option(args, "--map", 3, ["M202", "49", "15"])
    gap, dist, lift = map(float, option(args, "--view", 3, ["1.1", "9", "0.75"]))
    name, rows = args[0], []
    pictures = json.load(open(os.path.join(playbot.TOOL, "project", "resource", "enemy_pic.json"), encoding="utf8"))
    model = {}
    for number, picture in pictures.items():
        if picture.get("pic3d"):
            model.setdefault(os.path.basename(picture["pic3d"])[:-4].split("__")[0], number)
    for row in args[1].split(";"):
        cast = []
        for who in filter(None, row.split(",")):
            key, _, wear = who.partition(":")
            cast.append({"id": key, "player": key, "wear": wear.split("+") if wear else []} if key[0] == "P" else {"id": model.get(key, key)})
        rows.append(cast)
    shots = [{"name": c, "clip": SHOTS[c][0], "dir": SHOTS[c][1], "dist": dist, "pitch": 6.0, "lift": lift,
              "wait": WAIT.get(c, 650)} for c in clips]
    tool = playbot.TOOL
    os.makedirs(os.path.join(tool, "tmp", "rt_shot"), exist_ok=True)
    with open(os.path.join(tool, "tmp", "human_fit.json"), "w") as f:
        json.dump({"name": name, "rows": rows, "shots": shots, "gap": gap}, f)
    out = os.path.join(playbot.HERE, "..", "_art", "preview", "bot", name)
    os.makedirs(out, exist_ok=True)
    bx, bz = playbot.block(mid, float(x), float(z))
    log = os.path.join(out, "log.txt")
    steps = "bot " + "|".join(s.replace(" ", ",") for s in ["wait 1500", r"evalf ..\..\tools\human_fit_lineup.sk", "wait 200"])
    proc = engine_lock.launch([os.path.join(tool, "rpgcobo.exe"), "-testplay", "-map", mid, playbot.start_pos(mid, bx, bz),
                               "-rtvar", "G000", "-rtauto", "-debuglv", "9", "-rt", steps + ";lead P103"], cwd=tool, log=log)
    start = time.time()
    while time.time() - start < 60 + 6 * len(rows) * len(shots) and proc.poll() is None:
        time.sleep(1)
        if "[RT] BOT finished" in open(log, errors="replace").read():
            break
    engine_lock.stop(proc)
    playbot.convert_shots(name, out)
    for line in open(log, errors="replace"):
        if any(w in line for w in ("[HUMAN FIT]", "xception", "rror", "threw")):
            print(line.rstrip()[:200])
    print(os.path.abspath(out))


if __name__ == "__main__":
    main()
