"""Disposable native movement checks. Run with --engine or --effects."""
from pathlib import Path
import sys

import playbot


def run(name):
    root = Path(__file__).resolve().parents[1]
    script = root / "tools" / f"test_sumai_{name}.sk"
    key = f"sumai_{name}"
    position = ('M511', 46, 33) if name == 'effects' else ('M104', 40, 23)
    _, late = playbot._launch(key, *position, ["wait 2300", "evalf " + str(script)],
        vars_="G491,G100,G101", lv="30", lead="P103", party="P100", secs=95,
        quiet=True, hidden=True, fast=False, extra=["fakepad 1"])
    log = (root / "_art/preview/bot" / key / "log.txt").read_text(errors="replace")
    expected = "[CONTACT] DONE" if name == "contact" else "[VFX] DONE"
    assert not late and "BOT finished" in log and expected in log, key
    assert "Exception in thread" not in log and "Throwed in thread" not in log, key
    print(*[line for line in log.splitlines() if line.startswith(("[CONTACT]", "[SUMAIFX]"))], sep="\n")


if __name__ == "__main__":
    if "--engine" in sys.argv:
        run("contact")
    if "--effects" in sys.argv:
        run("effects")
