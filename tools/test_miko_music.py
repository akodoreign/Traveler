"""Observe native BGM sources across a contest or rehearsal with no volume changes.

python -B tools/test_miko_music.py [--hard] [--kabuki] [--stop] [--heads]
python -B tools/test_miko_music.py --pond
"""
import argparse
import re
from pathlib import Path

import playbot


def check_pond():
    steps = ["wait 2100", "evalf ../../tools/test_miko_pond.sk", "wait 350"]
    _, timeout = playbot.launch("soundpond", "M555", 74, 59, steps, lead="P101", lv="27",
                                secs=40, quiet=True, hidden=True)
    log = Path(__file__).resolve().parents[1] / "_art" / "preview" / "bot" / "soundpond" / "log.txt"
    data = log.read_text(errors="replace")
    for row in data.splitlines():
        if "[POND]" in row or "[RT] ambience" in row:
            print(row)
    assert not timeout and "[RT] BOT finished" in data, log
    for kind in ("dance", "kabuki"):
        assert f"[POND] {kind} garden=1 stage=0 exit=1" in data, log


def run(hard=False, kabuki=False, stop=False, heads=False):
    name = "sound" + ("kabuki" if kabuki else "") + ("hard" if hard else "easy") + ("stop" if stop else "")
    pick = "1" if hard else "0"
    lines = ["evalf ../../tools/test_miko_music.sk"]
    if heads:
        if kabuki or stop:
            raise ValueError("--heads requires a full shrine dance")
        name = "headshard" if hard else "headseasy"
        lines.append("evalf ../../tools/test_miko_heads.sk")
    if stop:
        lines.append("evalf ../../tools/test_miko_music_stop.sk")
    if kabuki:
        mid = "M555"
        pos = playbot.block(mid, 48, 42)
        # G426 follows the last curtain and precedes the unrelated duel.
        lines += ["wait 2000", "talkto %.1f %.1f" % playbot.block(mid, 48, 47),
                  "until G426 370000", "wait 1000"]
        options = dict(vars_="G403,G417,G418,G419,G420,G425", lv="44", secs=480,
                       lead="P101", choice="0,0," + pick)
    else:
        mid = "M501"
        pos = playbot.block(mid, 48, 12)
        lines += ["talkto %.1f %.1f" % playbot.block(mid, 48, 9),
                  "wait 9000", "until G1231 130000", "wait 4000"]
        options = dict(vars_="G202,G203,G204,G205", lv="22", secs=156, choice=pick)
    if stop:
        options["secs"] = 90
    _, timeout = playbot.launch(name, mid, *pos, lines, quiet=True, hidden=True, extra=["mini win"], **options)
    log = Path(__file__).resolve().parents[1] / "_art" / "preview" / "bot" / name / "log.txt"
    data = log.read_text(errors="replace")
    for row in data.splitlines():
        if any(tag in row for tag in ("[MUSIC]", "[AMBIENT]", "[HEADS]", "gripErr=", "[RT] BGM", "over - perfect")):
            print(row)
    assert not timeout and "[RT] BOT finished" in data, log
    assert not re.search(r"\[MUSIC\].*?(?:replay|wrong|overlap)=[1-9]", data), log
    assert re.search(r"\[AMBIENT\] samples=[1-9].* play loops=0", data), log
    assert re.search(r"\[AMBIENT\] samples=[1-9].* (?:ending|results) loops=0", data), log
    assert not re.search(r"\[AMBIENT\].*leaks=[1-9]", data), log
    scores = [127 if hard else 126]
    if kabuki:
        scores = [128] if stop else range(128, 132)
    for score in scores:
        assert re.search(rf"\[MUSIC\].*samples=[1-9].* play .*MU106- .*MU{score}\+", data), log
        assert re.search(rf"\[MUSIC\].* map .*MU{score}- .*MU106\+", data), log
    if stop:
        assert "[MUSIC] stop confirmed" in data, log
    else:
        assert ("kabuki: over - perfect" if kabuki else "dance: over - perfect") in data, log
    if heads:
        assert "[HEADS] stage restored" in data and "[HEADS] close=5" in data, log
        assert "gripErr=" in data and ("grade S," if hard else "grade A,") in data, log


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hard", action="store_true")
    parser.add_argument("--kabuki", action="store_true")
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--heads", action="store_true")
    parser.add_argument("--pond", action="store_true")
    options = vars(parser.parse_args())
    if options.pop("pond"):
        check_pond()
    else:
        run(**options)
