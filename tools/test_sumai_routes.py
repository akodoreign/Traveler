"""Play all three M511 bouts through the hostess or steward from fresh profiles."""
from pathlib import Path
import re
import sys

import playbot
import test_gallery

ROOT = Path(__file__).resolve().parents[1]


def run(hard):
    name = "sumai_steward" if hard else "sumai_hostess"
    x, z = (46, 36) if hard else (52, 34)
    script = Path(__file__).resolve().with_suffix(".sk")
    # Normal admission now requires the north gate, the exhibition and a
    # second conversation with the hostess. Hard still uses the steward.
    entry = [f"talkto {x} {z}"] if hard else test_gallery.normal_entry()
    steps = ["wait 2100", "evalf " + str(script), *entry, "until G499 690000"]
    if not hard:
        steps += test_gallery.receive_prize()
    steps += ["wait 1500", "vars G491 G499 G1231", "shot after"]
    _, late = playbot.launch(name, "M511", x, z - 3, steps,
        vars_="G491" if hard else "G489", lead="P103", lv="30",
        choice="0" if hard else test_gallery.NORMAL_CHOICES, fast=False, quiet=True, hidden=True,
        extra=["mini win", "minishot " + name, "hear"], secs=780 if hard else 1100)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    assert not late
    verify(log, hard)


def verify_variety(segment, label):
    # Inputs and count calls remain immediate. Compare identical optional
    # recordings within one bout, allowing 1 s for audio and clock jitter.
    from test_sumai_voices import routes
    groups = {"past", "foot1", "foot2", "foot3", "elbow", "good", "bad",
              "mid", "school", "start", "push", "edge", "back", "backme"}
    optional = {key: name for name, _, key, _ in routes() if name in groups}
    assert set(optional.values()) == groups
    seen = {}
    for key, when in re.findall(r"HEAR SAY (-?\d+) (\d+)", segment):
        if key in optional:
            if key in seen:
                gap = int(when) - seen[key]
                assert gap >= 29000, (label, optional[key], key, gap)
            seen[key] = int(when)
    assert seen, label


def verify(log, hard):
    print(*[s for s in log.splitlines() if s.startswith("[BRACKET]") or "HEAR CUT" in s], sep="\n")
    assert "BOT finished" in log and "[BRACKET] DONE" in log
    assert "Exception in thread" not in log and "BOT threw" not in log and "NOT set" not in log
    for kind in ("sumai_bard", "sumai_matsu", "sumai_wall"):
        label = kind + ("_hard" if hard else "")
        assert f"mini-game {label} result 1" in log
        assert f"[BRACKET] {kind} hard {int(hard)}" in log
        intro = log.split(f"mini-game {label} open")[1].split(f"[BRACKET] stretched and ready {kind}")[0]
        calls = re.findall(r"HEAR SAY (-?\d+)", intro)
        assert len(calls) == 2 and "HEAR CUT" not in intro and "HEAR SILENT" not in intro
        # The game records END at the next voiceStop, possibly after ready.
        segment = log.split(f"mini-game {label} open")[1].split(f"mini-game {label} result")[0]
        # A completed victory call may be logged at the next entrance.
        segment = segment[segment.index("HEAR SAY"):]
        verify_variety(segment, label)
        assert re.findall(r"HEAR END (-?\d+)", segment)[:2] == calls
    if hard:
        assert log.count("mawashi: got A218") == 1 and "All three, on Hard." in log
    else:
        assert "Got the Jade Tanto." in log and "mawashi: got A218" not in log
    # The referee's count and the response can straddle an audio buffer.
    # Check the entire run, not just the two names at each entrance.
    assert "HEAR CUT" not in log, [s for s in log.splitlines() if "HEAR CUT" in s]
    started = re.findall(r"HEAR SAY (-?\d+)", log)
    ended = re.findall(r"HEAR END (-?\d+)", log)
    assert started == ended, (len(started), len(ended))
    print("All three completed on", "Hard" if hard else "Normal")


if __name__ == "__main__":
    run("--hard" in sys.argv)
