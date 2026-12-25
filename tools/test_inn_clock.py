"""Engine regression for the inn clock and outdoor music. Run python tools/test_inn_clock.py."""
from pathlib import Path
import re
import tempfile

import map_photos
import playbot


def verify(log):
    checks = re.findall(r"\[CHECK\] (M\d+) day (\d+) hour ([0-9.]+) bgm (\w+) kind (\w+)", log)
    expected = [
        ("M120", 0, 3, "MU101", "in"),    # before and after declining
        ("M120", 0, 3, "MU101", "in"),
        ("M120", 1, 6, "MU101", "in"),    # accepted before dawn
        ("M101", 1, 22, "MU136", "live"),
        ("M101", 2, 6, "MU134", "live"),
        ("M211", 2, 19, "MU137", "live"),
        ("M211", 3, 5, "MU135", "live"),
        ("M362", 3, 14, "MU101", "live"),
        ("M362", 4, 6, "MU101", "live"),  # Crimson Blossom
    ]
    assert len(checks) == len(expected), checks
    for row, goal in zip(checks, expected):
        mid, day, hour, track, kind = row
        assert (mid, int(day), int(float(hour)), track, kind) == goal, (row, goal)
    assert re.findall(r"inn wake day (\d+) at 6\.0", log) == ["1", "4"]
    assert "BOT finished" in log


def main():
    name = "inn_clock"
    x, z = playbot.block("M362", 32, 20)
    with tempfile.TemporaryDirectory() as tmp:
        def script(stem, code):
            path = Path(tmp) / (stem + ".sk")
            path.write_text(code, encoding="utf8")
            return "evalf " + str(path)

        def prepare(mid, total):
            return script(mid + str(total), map_photos.PREPARE % (mid, total))

        check = script("clock", r'''local c = ::Rokugan.clock;
printf( "[CHECK] %s day %d hour %.3f bgm %s kind %s\n", ::rpgstage.mapid,
    c.day(), c.hour(), ::getBGMID(), ::Rokugan.dnKind( ::rpgstage.mapid));''')
        steps = [
            "wait 1500", check, "talkto 15 15", "wait 2400", check,
            "talkto 15 15", "wait 6600", check,
            prepare("M101", 46), "warp M101 101 20", "wait 3500", check,
            prepare("M101", 54), "wait 2600", check,
            prepare("M211", 67), "warp M211 24 18", "wait 3500", check,
            prepare("M211", 77), "wait 2600", check,
            prepare("M362", 86), "warp M362 %.1f %.1f" % (x, z - 3), "wait 2800",
            "equip P105 2 A145", check, "talkto %.1f %.1f" % (x, z),
            "wait 6900", check, "wait 500",
        ]
        _, late = playbot.launch(name, "M120", 15, 12, steps, lead="P105", lv="99", choice="1,0,0",
                                 quiet=True, hidden=True, secs=145, extra=["clock 3.0"])
        assert not late, "inn clock test timed out"
    log = Path(__file__).resolve().parents[1] / "_art/preview/bot" / name / "log.txt"
    verify(log.read_text(errors="replace"))
    print("Inn clock and outdoor music checks passed.")


if __name__ == "__main__":
    main()
