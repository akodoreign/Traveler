"""Game data kept out of the garbage collector's full passes is neither lost nor leaked (settleData in
project/system/baselib/conf.sk).
    python -E tools/test_settle_data.py          needs a free engine window"""
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import playbot  # noqa: E402


def main():
    playbot.launch("settle_data", "M101", 86, 48, ["wait 500", "evalf ../../tools/test_settle_data.sk"], secs=120.0, quiet=True)
    text = (HERE.parent / "_art/preview/bot/settle_data/log.txt").read_text(errors="replace")
    print(*re.findall(r"\[RT\] SETTLE FAIL.*", text), sep="\n")
    done = re.search(r"\[RT\] SETTLE done checks=(\d+) failed=(\d+) full pass ms=(\d+)", text)
    if not done:
        sys.exit("FAIL: the check did not finish (see _art/preview/bot/settle_data/log.txt)")
    print(f"{done[1]} checks, {done[2]} failed, full pass {done[3]} ms: {'OK' if done[2] == '0' else 'FAIL'}")
    sys.exit(0 if done[2] == "0" else 1)


if __name__ == "__main__":
    main()
