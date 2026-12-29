"""Autosaves: every five minutes (the last two are kept) and when the menu closes (RokuganAutosave.sk).
    python -E tools/test_autosave.py          needs a free engine window; picture of the Load screen in _art/preview/bot/autosave"""
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import playbot  # noqa: E402


def main():
    playbot.launch("autosave", "M101", 86, 48, ["wait 1500", "evalf ../../tools/test_autosave.sk"], secs=150.0, quiet=True, extra=["autosave"])
    text = (HERE.parent / "_art/preview/bot/autosave/log.txt").read_text(errors="replace")
    print(*re.findall(r"\[RT\] AUTOSAVE FAIL.*|.*compile error.*|.*Exception.*", text), sep="\n")
    done = re.search(r"\[RT\] AUTOSAVE done checks=(\d+) failed=(\d+)", text)
    if not done:
        sys.exit("FAIL: the check did not finish (see _art/preview/bot/autosave/log.txt)")
    print(f"{done[1]} checks, {done[2]} failed: {'OK' if done[2] == '0' else 'FAIL'}")
    sys.exit(0 if done[2] == "0" else 1)


if __name__ == "__main__":
    main()
