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
        ("M120", 0, 18, "MU101", "in"),   # same-day evening before dawn
        ("M120", 1, 6, "MU101", "in"),    # overnight
        ("M101", 1, 22, "MU136", "live"),
        ("M101", 2, 6, "MU134", "live"),
        ("M211", 2, 19, "MU137", "live"),
        ("M211", 3, 5, "MU135", "live"),
        ("M362", 3, 14, "MU101", "live"),
        ("M362", 4, 6, "MU101", "live"),  # Crimson Blossom
        ("M362", 4, 18, "MU101", "live"),
        ("M362", 5, 18, "MU101", "live"),  # no rewind at or after 6 pm
    ]
    assert len(checks) == len(expected), checks
    for row, goal in zip(checks, expected):
        mid, day, hour, track, kind = row
        assert (mid, int(day), int(float(hour)), track, kind) == goal, (row, goal)
    assert re.findall(r"inn wake day (\d+) at ([0-9.]+)", log) == [
        ("0", "18.0"), ("1", "6.0"), ("4", "6.0"), ("4", "18.0"), ("5", "18.0")]
    assert re.findall(r"CHOICE 1: Evening \(6 pm (\w+)\)", log) == ["today", "today", "tomorrow"]
    assert log.count("[CHECK] evening ready") == 3
    assert re.findall(r"\[CHECK\] recovered (\d+) money (\d+)", log) == [
        ("0", "100"), ("1", "100"), ("1", "100")]
    assert not any(error in log for error in ("Exception in thread", "BOT STUCK", "runtime error"))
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

        tired = script("tired", "foreach(p in ::rpgstat.members) if(p){ p.HP=1; p.MP=0; }")
        health = script("health", r'''local full = true;
foreach(p in ::rpgstat.members) if(p && (p.HP != p.MAXHP || p.MP != p.MAXMP)) full = false;
printf("[CHECK] recovered %d money %d\n", int(full), ::rpgstat.money);''')
        check = script("clock", r'''local c = ::Rokugan.clock;
printf( "[CHECK] %s day %d hour %.3f bgm %s kind %s\n", ::rpgstage.mapid,
    c.day(), c.hour(), ::getBGMID(), ::Rokugan.dnKind( ::rpgstage.mapid));
if( int(c.hour()) == 18 && ::Rokugan.sealHour(0, false)) printf("[CHECK] evening ready\n");''')
        steps = [
            "wait 1500", check, tired, "talkto 15 15", "wait 2400", check, health,
            "talkto 15 15", "wait 6600", check, health,
            "talkto 15 15", "wait 6600", check,
            prepare("M101", 46), "warp M101 101 20", "wait 3500", check,
            prepare("M101", 54), "wait 2600", check,
            prepare("M211", 67), "warp M211 24 18", "wait 3500", check,
            prepare("M211", 77), "wait 2600", check,
            # Stand directly in front of the maid, in reach of the counter.
            prepare("M362", 86), "warp M362 %.1f %.1f" % (x + .5, z - 1.1), "wait 2800",
            "equip P105 2 A145", "wait 4500", check, "talkto %.1f %.1f" % (x, z),
            "wait 6900", check,
            tired, "talkto %.1f %.1f" % (x, z), "wait 6900", check, health,
            "talkto %.1f %.1f" % (x, z), "wait 6900", check, "wait 500",
        ]
        _, late = playbot.launch(name, "M120", 15, 12, steps, lead="P105", lv="99", choice="2,1,0,0,1,1",
                                 quiet=True, hidden=True, secs=185, extra=["clock 3.0", "money 100"])
        assert not late, "inn clock test timed out"
    log = Path(__file__).resolve().parents[1] / "_art/preview/bot" / name / "log.txt"
    verify(log.read_text(errors="replace"))
    print("Inn clock and outdoor music checks passed.")


if __name__ == "__main__":
    main()
