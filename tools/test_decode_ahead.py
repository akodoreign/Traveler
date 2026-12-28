"""Pictures decoded ahead on the engine's threads are the plain loader's pictures, and a missing, broken or forgotten one
does no harm (decodeAhead in project/system/baselib/Graphics2D.sk).
    python -E tools/test_decode_ahead.py          needs a free engine window"""
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import playbot  # noqa: E402


def main():
    playbot.launch("decode_ahead", "M101", 86, 48, ["wait 500", "evalf ../../tools/test_decode_ahead.sk"], secs=120.0, quiet=True)
    text = (HERE.parent / "_art/preview/bot/decode_ahead/log.txt").read_text(errors="replace")
    print(*re.findall(r"\[RT\] DECODE FAIL.*", text), sep="\n")
    done = re.search(r"\[RT\] DECODE done checks=(\d+) failed=(\d+)", text)
    if not done:
        sys.exit("FAIL: the check did not finish (see _art/preview/bot/decode_ahead/log.txt)")
    print(f"{done[1]} checks, {done[2]} failed: {'OK' if done[2] == '0' else 'FAIL'}")
    sys.exit(0 if done[2] == "0" else 1)


if __name__ == "__main__":
    main()
