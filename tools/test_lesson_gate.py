"""Launch in the west portal and on the practice road, including a legacy road save."""
from pathlib import Path

import playbot

for mid in ("M098", "M097"):
    name = "gate_" + mid
    playbot.start_pos = lambda *args: "[0.7,2.5,12.0,0.0]" if mid == "M098" else "[80.0,3.5,10.0,0.0]"
    steps = ["untilmap M098 15000", "wait 1800", "tap esc", "hold left 450",
             "evalf ../../tools/test_lesson_gate.sk", "hold delete 1600", "evalf ../../tools/test_lesson_return.sk", "wait 1200"]
    playbot.launch(name, mid, 1, 24, steps, vars_="G000", lv="1", fast=False, secs=75,
                   hidden=True, quiet=True, extra=["hear"])
    log = (Path(__file__).resolve().parents[1] / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    for text in ("gate and opening audio passed", "held skip safely through speech", "LESSON left early",
                 "LESSON restored the prologue", "BOT finished"):
        if text not in log or " threw " in log or "Exception in thread" in log:
            raise AssertionError(f"Review {name} game log for {text}")
    assert "HEAR CUT" not in log, "Early hold cut off a recording"
    print(mid, "Yosai, west gate, held skip and intentional exit passed")
