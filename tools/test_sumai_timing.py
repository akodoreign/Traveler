"""Normal-speed entrance, crowd, pin and kick-out playback in a disposable arena."""
from pathlib import Path
import re
import playbot
from test_sumai_voices import routes

ROOT = Path(__file__).resolve().parents[1]


def verify_log(log):
    assert "BOT finished" in log and "[TIMING] PASS" in log
    assert "HEAR CUT" not in log and "HEAR SILENT" not in log
    assert "Exception in thread" not in log
    keys = re.findall(r"HEAR SAY (-?\d+)", log)
    assert keys == re.findall(r"HEAR END (-?\d+)", log), keys
    table = {(label, slot): k for label, slot, k, _ in routes()}
    intro = [k for (label, _), k in table.items() if label == "entrance"]
    assert keys[:5] == [intro[2], intro[3], table["foot1", 0], intro[3], table["fin_hug", 0]], keys
    assert keys[5] == table["elbow", 0] and keys[6] in {
        k for (label, _), k in table.items() if label == "kick"
    }, keys
    assert len(keys) == 7, keys
    print("Wall, Shizue, short, Shizue, aside, elbow and kick-out completed", keys)


if __name__ == "__main__":
    label = "sumai_timing"
    script = Path(__file__).resolve().with_suffix(".sk")
    _, late = playbot.launch(label, "M511", 46, 33,
        ["wait 2300", "evalf " + str(script), "until G499 58000", "wait 500"],
        vars_="G491", lv="30", lead="P103", secs=93, quiet=True, hidden=True,
        fast=False, extra=["hear"])
    assert not late
    verify_log((ROOT / "_art/preview/bot" / label / "log.txt").read_text(errors="replace"))
