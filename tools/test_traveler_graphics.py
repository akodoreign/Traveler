"""Exercise the actual scene passes, options, fallback and laptop mode on Windows."""
from pathlib import Path
import re

import playbot


def run(laptop):
    name = "graphics_laptop" if laptop else "graphics_auto"
    steps = ["wait 600", "evalf ../../tools/test_traveler_graphics.sk"]
    playbot.launch(name, "M101", 86, 48, steps, secs=90.0, quiet=True, hidden=True, laptop=laptop)
    logfile = Path(playbot.HERE).parent / "_art" / "preview" / "bot" / name / "log.txt"
    text = logfile.read_text(errors="replace")
    for line in text.splitlines():
        if "[RT GPU]" in line:
            print(line)
    if "SKFX load failure" in text or not re.search(r"\[RT GPU\] done checks=[1-9]\d* failed=0\b", text):
        raise SystemExit(f"Graphics test failed, see {logfile}")


if __name__ == "__main__":
    run(False)
    run(True)
