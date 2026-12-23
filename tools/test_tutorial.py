"""Engine test: the lesson with Togashi Yosai, from the prologue's question to the prologue going on (tools/test_tutorial.sk plays).

python -X utf8 -E tools/test_tutorial.py [--voices] [--fight] [--secs 420]     -> _art/preview/bot/tutorial/ (log + one picture a step)
--voices: at the game's own pace with every line heard out; without: silent, a line lasts as long as it takes to read."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import playbot  # noqa: E402


def main():
    voices = "--voices" in sys.argv
    secs = float(sys.argv[sys.argv.index("--secs") + 1]) if "--secs" in sys.argv else 420.0
    playbot.start_pos = lambda mid, bx, bz: "[19.0,3.5,3.5,0.0]"
    fight = "--fight" in sys.argv                                         # only the second half: the road west and the fight
    if fight:
        playbot.start_pos = lambda mid, bx, bz: "[80.0,3.5,14.0,0.0]"
        lines = ["evalf ../../tools/test_tutorial_fight.sk", "evalf ../../tools/test_tutorial.sk", "untilmap M099 %d" % int(secs * 1000), "wait 7000"]
    else:
        lines = ["evalf ../../tools/test_tutorial.sk", "wait 2000", "answer 1", "untilmap M098 60000", "untilmap M099 %d" % int(secs * 1000), "wait 7000"]
    playbot.launch("tutorial", "M097" if fight else "M099", 38, 7, lines, vars_="G000", lv="1", secs=secs, quiet=True, choice="1", fast=not voices,
                   extra=["rthear"] if voices else [])
    log = open(os.path.join(HERE, "..", "_art", "preview", "bot", "tutorial", "log.txt"), errors="replace").read()
    for ln in log.splitlines():
        if re.search(r"LESSON|\bTUT\b|rror|xception|line \d+|SUKI!|weak hit|BOT finished|CHOICE", ln):
            print(ln[ln.find("[RT]"):][:170] if "[RT]" in ln else ln[:170])
    steps = len(re.findall(r"LESSON (?:says|shows): ", log))
    ok = "LESSON done" in log and re.search(r"after: map (?!M09[78])", log) and "xception" not in re.sub(r"(?m)^(?:serializable class|Failed to load sharedstat).*$", "", log)
    print("lesson:", "OK" if ok else "FAILED", steps, "lines")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
