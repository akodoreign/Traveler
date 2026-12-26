"""Yosai's inn conversation and the two clues. Add --engine for normal playback."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

from pack_voices import key

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
VO = PROJECT / "resource/voice_en"
SPEAKER = "Togashi Yosai"
INTRO = ["-1159093461", "-1467849361", "-1059440379"]
ACCEPT, DECLINE, FULL, RAT = "-540341580", "445322935", "2038223542", "881988954"
ORDER = INTRO + [DECLINE, RAT, FULL, ACCEPT]
LINES = set(ORDER)
RETIRED = "-1176577000"


def speech(node):
    if isinstance(node, dict):
        if node.get("cmd") == "cmd_showmsg" and node.get("name") == SPEAKER:
            yield node
        for child in node.values():
            yield from speech(child)
    elif isinstance(node, list):
        for child in node:
            yield from speech(child)


def spoken(page):
    return [(key(SPEAKER, c["text"]), c.get("emo")) for c in speech(page)
            if key(SPEAKER, c["text"]) in LINES]


def inns(maps):
    for mid, area in maps.items():
        if isinstance(area, dict):
            for eid, ev in area.get("event", {}).items():
                if isinstance(ev, dict) and ev.get("mdlid") == "EP309" and spoken(ev):
                    yield mid, eid, ev


class YosaiVoice(unittest.TestCase):
    def test_inn_sources_and_coverage(self):
        import gen_maps as gm

        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        routes = json.loads((VO / "events.json").read_bytes())
        emotions = json.loads((TOOLS / "bust_emotions.json").read_bytes())
        total = Counter()
        locations = set()
        for mid, eid, ev in inns(maps):
            self.assertNotIn(mid, locations)
            locations.add(mid)
            src = gm.Events(None)
            src.pos = lambda *a: ev["pos"]
            gm.yosai_inn(src, *ev["pos"][::2], mid)
            gm.party_npc_pass(src)
            authored = src.ev["#1#"]
            self.assertEqual(authored["mdlid"], ev["mdlid"])
            free = [gm.flag("G608", False), gm.flag("G759", False), gm.flag("G1352", False)]
            repeat = [gm.flag("G607"), *free]
            first = free if mid in gm.YOSAI_MEET else repeat
            for actor in (authored, ev):
                self.assertEqual(actor["reqs0"], first, mid)
                self.assertEqual([p["reqs"] for p in actor["page"]], [first, repeat], mid)
            self.assertEqual([spoken(p) for p in authored["page"]], [spoken(p) for p in ev["page"]], mid)
            for page, body in enumerate(ev["page"]):
                self.assertNotIn(SPEAKER, routes.get(mid, {}).get(eid.strip("#"), {}).get(str(page), {}))
                actual = [k for k, emo in spoken(body)]
                want = INTRO if not page and mid in gm.YOSAI_MEET else []
                if page and mid == "M111":
                    want = [RAT]
                if actual:
                    self.assertEqual(actual, want + [ACCEPT, DECLINE, FULL], (mid, page))
                total.update(actual)
                for cmd in speech(body):
                    k = key(SPEAKER, cmd["text"])
                    if k in LINES:
                        self.assertEqual(cmd["emo"], "neutral" if k in [INTRO[2], RAT] else "happy")
                        self.assertEqual(cmd["emo"], emotions[SPEAKER + "\t" + cmd["text"]])
        self.assertGreaterEqual(len(locations), 41)
        self.assertGreaterEqual(total[INTRO[0]], 10)
        self.assertEqual(total[RAT], 1)
        self.assertEqual(total[DECLINE], len(locations) + total[INTRO[0]])
        self.assertEqual(total, Counter(k for k, emo in spoken(maps)))
        self.assertNotIn(RETIRED, {key(SPEAKER, c["text"]) for c in speech(maps)})

    def test_single_cast_and_pack(self):
        roles = json.loads((TOOLS / "_speaker_voices.json").read_bytes())
        self.assertEqual([name for name, actor in roles.items() if actor == "yosai"], [SPEAKER])
        index = json.loads((VO / "index.json").read_bytes())["lines"]
        self.assertNotIn(RETIRED, index)
        slices = set()
        for k in LINES:
            pack, start, length = index[k]
            with (VO / f"voice{pack:02}.pak").open("rb") as f:
                f.seek(start)
                clip = f.read(length)
            self.assertTrue(clip.startswith(b"OggS") and len(clip) == length)
            slices.add((pack, start, length))
        self.assertEqual(len(slices), len(LINES))


def engine():
    import playbot
    label = "yosai_voices"
    probe = str(Path(__file__).resolve().with_suffix(".sk"))
    with patch.object(playbot, "start_pos", return_value="[6.5,1.0,5.0,0.0]"):
        _, late = playbot.launch(label, "M111", 13, 10,
            ["wait 2400", "evalf " + probe, "until G499 75000", "wait 600"],
            vars_="G054=false,G608=false,G1352=false,G607=false,G499=false", lead="P100", lv="6",
            hidden=True, quiet=True, fast=False, extra=["hear"], secs=100)
    log = (ROOT / "_art/preview/bot" / label / "log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log and "Exception in thread" not in log
    maps = json.loads((PROJECT / "data/map.json").read_bytes())
    expected = Counter((mid, k) for mid, _, ev in inns(maps) for k, emo in spoken(ev))
    heard = re.findall(r"\[YOSAI\] (M\d+) (-?\d+)", log)
    assert Counter((m, k) for m, k in heard if k in LINES) == expected
    assert re.findall(r"\[YOSAI\] live Togashi Yosai (-?\d+)", log) == ORDER
    assert re.findall(r"\[RT\] voice (-?\d+) Togashi Yosai", log) == ORDER
    for k in ORDER:
        assert "HEAR END " + k in log and "HEAR CUT " + k not in log
    assert "[YOSAI] closed 7" in log
    print("Confirmed", sum(expected.values()), "inn commands and seven full performances")


if __name__ == "__main__":
    if "--engine" in sys.argv:
        engine()
    else:
        unittest.main()
