"""Run the native effect probes in temporary battles on the laptop preset.

From an isolated checkout on Windows run python tools/test_battle_effects_live.py.
The game log for each probe stays under _art/preview/bot.
"""
from pathlib import Path
import subprocess
import time


ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "_tools/rpgcobo-tool"
FAILURES = ("Exception in thread", "compile error", "TEST FAIL", " threw ",
            "ABILITY PRESENT fallback", "IMPACT fallback")


def verify(log, minimum):
    count = log.count("[VFX] PASS ")
    if "[VFX] DONE" not in log or count < minimum or any(s in log for s in FAILURES):
        errors = [line for line in log.splitlines() if any(s in line for s in FAILURES)]
        raise AssertionError("\n".join(errors[-6:]) or f"Incomplete battle probe ({count}/{minimum})")
    return count


def probe(bank, minimum, extra=()):
    import engine_lock

    folder = ROOT / "_art/preview/bot" / ("effects_" + bank)
    folder.mkdir(parents=True, exist_ok=True)
    output = folder / "log.txt"
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    args = [str(GAME / "rpgcobo.exe"), "-testplay", "-battle", "M001", "3",
            "-debuglv", "20", "-rtfast", "-rtbot", f"evalf,../../tools/test_{bank}_effects.sk",
            "-rt-laptop", *extra]
    with output.open("w") as stream:
        proc = engine_lock.launch(args, cwd=GAME, log=stream, startupinfo=startup)
        try:
            until = time.monotonic() + 180
            while proc.poll() is None and time.monotonic() < until:
                log = output.read_text(errors="replace")
                if "[VFX] DONE" in log or "BOT finished" in log or any(s in log for s in FAILURES):
                    break
                time.sleep(.25)
        finally:
            engine_lock.stop(proc)
            proc.wait(timeout=10)
    count = verify(output.read_text(errors="replace"), minimum)
    print(f"{bank} passed {count} native checks. Log at {output}", flush=True)


if __name__ == "__main__":
    probe("condition", 72)
    probe("kami", 58, ("-rt", "lead P104;party P100,P101,P103"))
    probe("ink", 20)
