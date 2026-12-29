"""Tamotsu's telescope. Pass --engine to exercise the battle callback and species memory."""
import json
from pathlib import Path
import subprocess
import sys
import time
import unittest

TOOL = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool"


def battle():
    import engine_lock
    import onlyone
    args = [str(TOOL / "rpgcobo.exe"), "-testplay", "-battle", "M001", "4", "-debuglv", "20",
            "-rtfast", "-rt", "lead P106;party P106;bot evalf,../../tools/test_spyglass.sk", "-rt-laptop"]
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    dest = TOOL.parents[1] / "_art/preview/spyglass.log"
    dest.parent.mkdir(parents=True, exist_ok=True)
    errors = (" threw ", "Exception in thread", "compile error", "AN ERROR")
    with onlyone.lock("engine", 150), dest.open("w") as log:
        proc = engine_lock.launch(args, cwd=TOOL, stdout=log, stderr=subprocess.STDOUT, startupinfo=startup)
        try:
            limit = time.monotonic() + 90
            while proc.poll() is None and time.monotonic() < limit:
                text = dest.read_text(errors="replace")
                if any(s in text for s in ("BOT finished", *errors)):
                    break
                time.sleep(.25)
        finally:
            engine_lock.stop(proc)
    text = dest.read_text(errors="replace")
    print("\n".join(s for s in text.splitlines() if "[GLASS]" in s or "Spyglass" in s or " threw " in s))
    assert "[GLASS] complete" in text and not any(s in text for s in errors), dest


class Spyglass(unittest.TestCase):
    def test_school_skill(self):
        sk = json.loads((TOOL / "project/data/skill.json").read_bytes())["S545"]
        self.assertTrue(sk["rt_school"])
        self.assertEqual(sk["name"], "Gaijin Spyglass")
        self.assertEqual(sk["cmdtgt"], 7)
        self.assertEqual(sk["consume"], [1, 6])
        self.assertEqual(sk["dmgrate"], [0., 0.])


if __name__ == "__main__":
    if sys.argv[1:] == ["--engine"]:
        battle()
    else:
        unittest.main()
