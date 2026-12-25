"""Engine test: the lesson with Togashi Yosai, from the prologue's question to the prologue going on (tools/test_tutorial.sk plays).

python -X utf8 -E tools/test_tutorial.py [--voices] [--fight] [--secs 420]     -> _art/preview/bot/tutorial/ (log + one picture a step)
--voices: at the game's own pace with every line heard out; without: silent, a line lasts as long as it takes to read."""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import playbot  # noqa: E402
import tutorial_voice  # noqa: E402


def main():
    tutorial_voice.audit()
    voices = "--voices" in sys.argv
    secs = float(sys.argv[sys.argv.index("--secs") + 1]) if "--secs" in sys.argv else 420.0
    playbot.start_pos = lambda mid, bx, bz: "[19.0,3.5,3.5,0.0]"
    fight = "--fight" in sys.argv                                         # only the second half: the road west and the fight
    if fight:
        # Enter the road normally. Loading M097 directly now recovers a stranded save.
        playbot.start_pos = lambda mid, bx, bz: "[21.5,3.5,10.75,0.0]"
        lines = ["evalf ../../tools/test_tutorial_fight.sk", "evalf ../../tools/test_tutorial.sk", "evalf ../../tools/test_lesson_return.sk", "wait 7000"]
    else:
        lines = ["evalf ../../tools/test_tutorial.sk", "wait 2000", "answer 1", "untilmap M098 60000", "evalf ../../tools/test_lesson_return.sk", "wait 7000"]
    playbot.launch("tutorial", "M098" if fight else "M099", 38, 7, lines, vars_="G000", lv="1", secs=secs, quiet=True, choice="1", fast=not voices,
                   extra=(["hear"] if voices else []) + (["clock 22.35"] if fight else []), hidden=True)
    log = open(os.path.join(HERE, "..", "_art", "preview", "bot", "tutorial", "log.txt"), errors="replace").read()
    for ln in log.splitlines():
        if re.search(r"LESSON|\bTUT\b|rror|xception|line \d+|SUKI!|weak hit|BOT finished|CHOICE", ln):
            print(ln[ln.find("[RT]"):][:170] if "[RT]" in ln else ln[:170])
    steps = len(re.findall(r"LESSON (?:says|shows): ", log))
    ok = "LESSON restored the prologue" in log and "LESSON done" in log and re.search(r"after: map (?!M09[78])", log) and "xception" not in re.sub(r"(?m)^(?:serializable class|Failed to load sharedstat).*$", "", log)
    if not fight:
        ok = ok and "commits the training blade" in log and "LESSON player: equipped" in log
    if voices:
        ok = ok and "LESSON says: " in log and "LESSON shows: " not in log
    ok = ok and "Straw Samurai clear, ordinary road fog retained" in log
    ok = ok and "TUT step 23 won" in log and "TUT picks Attack" in log.split("TUT step 23 won")[-1]
    # The normal engine exit from TurnBattleRunner uses wakeupThrow("battleend").
    errors = re.sub(r'(?m)^Throwed in thread ""TurnBattle Thread"": "battleend"\s*$', '', log)
    ok = ok and not any(s in errors for s in ("compile error", " threw ", "Throwed in thread", "no command ", "already done:"))
    if voices:
        ok = ok and "HEAR CUT" not in log.split("LESSON done")[0]
    print("lesson:", "OK" if ok else "FAILED", steps, "lines")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
