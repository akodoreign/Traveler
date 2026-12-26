"""Native test for the cove lesson and Gendo's next action against two kappa."""
import re
import subprocess
import time

import engine_lock
import playbot
from test_battle_effects_live import GAME, ROOT


def main():
    name = "kappa_bow"
    folder = ROOT / "_art/preview/bot" / name
    _, late = playbot._launch(name, "M318", 34, 21, ["wait 2800", "vars G741 G757", "pos"],
                              vars_="G741", lead="P102", lv="25", hidden=True, quiet=True, secs=70)
    log = (folder / "log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log and "BOT var G757 = true" in log
    assert "Then you've bowed to a crab" in log and "Gendo learns the Bow." in log

    # Give him enough HP to see the opening even if both kappa attack first.
    # The actual encounter is group 1 on M318, not the map used for scenery.
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = subprocess.SW_HIDE
    args = [str(GAME / "rpgcobo.exe"), "-testplay", "-battle", "M318", "1",
            "-debuglv", "50", "-rtfast", "-rtauto", "-rtvar", "G741,G757", "-rt", "lead P102"]
    out = folder / "kappa.txt"
    with out.open("w") as stream:
        proc = engine_lock.launch(args, cwd=GAME, log=stream, startupinfo=startup)
        try:
            end = time.monotonic() + 120
            while proc.poll() is None and time.monotonic() < end:
                s = out.read_text(errors="replace")
                if any(k in s for k in ("[RT] victory bonus", "DEFEATED", "Exception in thread", "compile error")):
                    break
                time.sleep(.5)
        finally:
            engine_lock.stop(proc)
            proc.wait(timeout=10)
    log = out.read_text(errors="replace")
    assert "Exception in thread" not in log and "compile error" not in log
    opened = log.index("SUKI! Kappa is open")
    assert "Kitsuki Gendo skill=Bow attack" in log[:opened] and "it bows back" in log[:opened]
    strike = re.search(r"EXEC SkillCommand src=Kitsuki Gendo skill=(.+?) attack", log[opened:])
    assert strike and strike[1] != "Bow", "Gendo bowed twice instead of attacking an open kappa"
    assert "[RT] victory bonus" in log, "Check " + str(out)
    print("Learned Bow, opened a kappa, followed with", strike[1], "and won the fight.")


if __name__ == "__main__":
    main()
