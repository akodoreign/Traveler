"""Spoken lines in the real game, at normal speed: two recordings played and timed against the files, silence for an
unrecorded line and at volume 0, a second line cuts the first, and the narrator is heard when a barrel is searched.
python -E tools/test_voice.py        (not beside the voice recorder: both need the graphics card)"""
import json
import os
import re
import sys

import pack_voices as pv
import playbot as pb

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    m = json.load(open(os.path.join(HERE, "../_tools/rpgcobo-tool/project/data/map.json"), encoding="utf-8"))
    said = []

    def walk(o):
        for v in (o if isinstance(o, list) else o.values()):
            if isinstance(v, (list, dict)):
                walk(v)
        if isinstance(o, dict) and o.get("cmd") == "cmd_showmsg" and o.get("name") == "Kaiu smith":
            said.append(o["text"])
    ev = m["M101"]["event"]["#12#"]
    walk(ev)
    x, _, z = m["M101"]["event"]["#503#"]["pos"][:3]                       # (a barrel with something in it: the narrator tells)
    src = open(os.path.join(HERE, "test_voice.sk"), encoding="utf-8").read().replace("::VOICE_LINE", json.dumps(said[0], ensure_ascii=False))
    os.makedirs(os.path.join(pb.TOOL, "tmp", "bot"), exist_ok=True)
    open(os.path.join(pb.TOOL, "tmp", "bot", "test_voice.sk"), "w", encoding="utf-8", newline="\n").write(src)
    pb.launch("voice", "M101", x, z + 3, ["wait 2500", "evalf tmp/bot/test_voice.sk", "wait 500", "talkto %g %g" % (x, z), "wait 9000"], secs=90, quiet=True, fast=False)
    log = open(os.path.join(HERE, "../_art/preview/bot/voice/log.txt"), encoding="utf-8", errors="replace").read()
    lines = [ln for ln in log.splitlines() if "VOICE TEST" in ln or "[RT] voice" in ln]
    print("\n".join(lines))
    played = [int(x) for x in re.findall(r"played (\d+) ms", log)]
    after = log.split("VOICE TEST COMPLETE")[-1]
    want = {"independent sliders": log.count("VOICE TEST sliders passed") == 4,
            "two recordings played": len(played) >= 2 and min(played[:2] or [0]) > 700, "two silences": log.count("VOICE TEST silent") == 2,
            "one voice at a time": bool(re.search("first playing (false|null), second playing true", log)), "narrator heard at a barrel": bool(re.search(r"\[RT\] voice -?\d+ *\r?\n", after)),
            "no script error": "Exception in thread" not in log}
    print(want)
    return 0 if all(want.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
