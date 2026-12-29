"""Run with --engine for a disposable, manual battle on both display profiles."""
from pathlib import Path
import subprocess
import sys
import time

import engine_lock
import onlyone

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "_tools/rpgcobo-tool"


def battle(profile):
    args = [str(GAME / "rpgcobo.exe"), "-testplay", "-battle", "M001", "14", "-debuglv", "40"]
    if profile == "laptop":
        args.append("-rt-laptop")
    args += ["-rt", "lead P104;bot evalf,../../tools/test_void_shoulders.sk"]
    start = subprocess.STARTUPINFO()
    start.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    start.wShowWindow = subprocess.SW_HIDE
    path = ROOT / "_art/preview" / f"void_shoulders_{profile}.log"
    path.parent.mkdir(parents=True, exist_ok=True)
    errors = (" threw ", "Exception in thread", "compile error", "AN ERROR")
    with onlyone.lock("engine", 300), path.open("w") as log:
        proc = engine_lock.launch(args, cwd=GAME, stdout=log, stderr=subprocess.STDOUT, startupinfo=start)
        try:
            deadline = time.monotonic() + 95
            while proc.poll() is None and time.monotonic() < deadline:
                if any(s in path.read_text(errors="replace") for s in ("BOT finished", *errors)):
                    break
                time.sleep(.4)
        finally:
            engine_lock.stop(proc)
    text = path.read_text(errors="replace")
    assert "BOT finished" in text and "[VOID] PASS" in text and not any(s in text for s in errors), path
    print(profile, text.count("[VOID] key"), "bumper checks and click cycle passed")


if __name__ == "__main__" and sys.argv[1:] == ["--engine"]:
    for profile in ("desktop", "laptop"):
        battle(profile)
