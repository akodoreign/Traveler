"""Native captures of the title screen (M000) through the in-game test player: the title's own autoexec runs (camera,
start menu); the bot only waits and takes screenshots, then optionally taps keys to exercise the menu.

python -E capture_title.py TAG [--shots 6] [--gap 5000] [--first 3000] [--pick m1] [--secs 150]
  -> _art/preview/bot/title_TAG/title_TAG_00.png ... and log.txt
Waits on tools/engine_lock.py; kills only its own engine.
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools"))
import playbot  # noqa: E402


def main():
    a = sys.argv[1:]
    opt = {"--shots": "6", "--gap": "5000", "--first": "3000", "--keys": "", "--secs": "150", "--pick": ""}
    for k in list(opt):
        if k in a:
            i = a.index(k)
            opt[k] = a[i + 1]
            del a[i:i + 2]
    tag = "title_" + a[0]
    lines = ["wait %s" % opt["--first"]]
    for n in range(int(opt["--shots"])):
        if n:
            lines.append("wait %s" % opt["--gap"])
        lines.append("shot %s_%02d" % (tag, n))
    for step in [s.strip() for s in opt["--keys"].split(";") if s.strip()]:
        lines.append(step)
    playbot.start_pos = lambda mid, bx, bz: "[44.0,3.5,31.5,0.0]"        # M000 is not a gen_maps map
    extra = ["titlepick " + opt["--pick"]] if opt["--pick"] else None          # -rttitlepick: the menu picks m1/m2/...
    kept, timed_out = playbot.launch(tag, "M000", 88, 63, lines, secs=float(opt["--secs"]), extra=extra)
    for ln in kept:
        print(ln)
    print("timed out" if timed_out else "finished", REPO / "_art/preview/bot" / tag)


if __name__ == "__main__":
    main()
