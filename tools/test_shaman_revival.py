"""Native battle regression for the Egg Caves' one-round minion revival."""
from pathlib import Path
import re
import subprocess
import sys
import time

import engine_lock

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "_tools/rpgcobo-tool"


def check(gid):
    assert gid in (10, 11)
    tag = f"revive{gid}"
    out = ROOT / "_art/preview" / tag
    out.mkdir(parents=True, exist_ok=True)
    log = out / "test.log"
    raw = TOOL / "tmp/rt_shot/bot_revive_check.raw"
    raw.parent.mkdir(parents=True, exist_ok=True)
    args = [str(TOOL/"rpgcobo.exe"), "-testplay", "-battle", "M001", str(gid),
            "-debuglv", "10", "-rtfast", "-rt", "lead P100;bot evalf,../../tools/test_shaman_revival.sk;-laptop"]
    info = subprocess.STARTUPINFO()
    info.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    info.wShowWindow = subprocess.SW_HIDE
    with log.open("wb") as f:
        proc = engine_lock.launch(args, cwd=TOOL, stdout=f, stderr=subprocess.STDOUT, startupinfo=info)
        try:
            end = time.monotonic() + 55
            while proc.poll() is None and time.monotonic() < end:
                time.sleep(.4)
                text = log.read_text(errors="replace")
                if re.search(r"\[REVIVE\] complete|Exception in thread|BOT evalf .* threw|compile error", text):
                    time.sleep(.5)
                    break
        finally:
            engine_lock.stop(proc)
    text = log.read_text(errors="replace")
    for line in text.splitlines():
        if re.search(r"REVIVE|stands alone|raises its minions|Exception in thread|BOT evalf|compile error", line):
            print(line[:175])
    assert "[REVIVE] complete" in text and "[REVIVE] delay 1" in text
    assert "Nezumi Shaman raises its minions (2)" in text
    assert text.count("[REVIVE] E102 native live1 visible1 fx0") == (2 if gid == 10 else 1)
    if gid == 11:
        assert re.search(r"\[REVIVE\] E122 (native live1 visible1 fx0|classic live1)", text)
    from playbot import convert_shots
    convert_shots("revive", str(out))


if __name__ == "__main__":
    for gid in sys.argv[1:] or ["10", "11"]:
        check(int(gid))
