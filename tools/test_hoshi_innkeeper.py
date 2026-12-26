"""Hoshi's counter and the shared X014 service. --engine ordinary, paid, short, room, story or elsewhere."""
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
VO = PROJECT / "resource/voice_en"
CHECK = "evalf " + str(Path(__file__).resolve().with_suffix(".sk"))
NAME, ID = "Innkeeper", "hoshi_innkeeper"
OPEN, PAID, SHORT, STORY = "-1693788959", "-1818066997", "1358270693", "-1048073397"
WELCOME, REST, MORNING = "-1861228518", "418194640", "-1032111254"
SERVICE = [WELCOME, REST, MORNING]


def speech(node):
    if isinstance(node, dict):
        if node.get("cmd") == "cmd_showmsg":
            yield node
        for child in node.values():
            yield from speech(child)
    elif isinstance(node, list):
        for child in node:
            yield from speech(child)


class HoshiInnkeeper(unittest.TestCase):
    def test_person_and_shared_service(self):
        import gen_maps as gm
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        actor = maps["M120"]["event"]["#2#"]
        self.assertEqual(actor["mdlid"], "EP339")
        named = lambda e: [(c["text"], c["emo"]) for c in speech(e) if c["name"] == NAME]
        generated = gm.make("M120")[1].ev["#2#"]
        self.assertEqual(named(actor), named(generated))
        self.assertEqual([emo for _, emo in named(actor)], ["neutral", "happy", "neutral", "happy"])
        self.assertEqual([key(NAME, t, npc_id=ID) for t, _ in named(actor)], [OPEN, PAID, SHORT, STORY])
        macro = json.loads((PROJECT / "data/macro.json").read_bytes())["X014"]
        text = [c["text"] for c in speech(macro) if not c["name"] and not c["text"].startswith("$")]
        self.assertEqual([key(NAME, t, npc_id=ID) for t in text], SERVICE)
        routes = json.loads((VO / "events.json").read_bytes())
        self.assertEqual(routes["M120"]["2"], {str(i): {NAME: ID} for i in range(3)})
        self.assertTrue(all(ID not in json.dumps(v) for m, v in routes.items() if m != "M120"))
        index = json.loads((VO / "index.json").read_bytes())["lines"]
        for k in [OPEN, PAID, SHORT, STORY, *SERVICE]:
            pack, start, length = index[k]
            with (VO / f"voice{pack:02}.pak").open("rb") as f:
                f.seek(start)
                clip = f.read(length)
            self.assertTrue(clip.startswith(b"OggS") and len(clip) == length)
        self.assertTrue(all(key("", t) not in index for t in text))
        self.assertTrue(all(key(NAME, t) not in index for t, _ in named(actor)))
        self.assertTrue(all(key(NAME, c["text"]) in index for m in ["M285", "M349", "M360", "M424"]
                            for c in speech(maps[m]) if c["name"] == NAME))


def engine(case):
    import playbot
    label, mid = "hoshi_inn_" + case, "M120"
    x, z = 15, 15
    flags, money = "G061=3", 100
    if case == "elsewhere":
        mid, x, z = "M111", 11, 9
    elif case in ("paid", "short", "room"):
        flags = "G061=0"
        if case == "short":
            money = 15
    elif case == "story":
        flags += ",G021"
    choice, times, heard = {
        "ordinary": ("1,0", [10000, 29000], [WELCOME, *SERVICE]),
        "elsewhere": ("1", [4500], []),
        "story": ("1,1", [9500, 9500], [STORY, STORY]),
        "paid": ("0", [20200], [OPEN, PAID]),
        "short": ("0", [13200], [OPEN, SHORT]),
        "room": ("1,0", [34900], [OPEN, *SERVICE]),
    }[case]
    steps = ["wait 2100", CHECK]
    for ms in times:
        steps += [f"talkto {x} {z}", f"wait {ms}", CHECK]
    _, late = playbot.launch(label, mid, x, z + 2, steps + ["pos"], vars_=flags, lead="P100", lv="5",
                             choice=choice, extra=["clock 17", "hear", f"money {money}"],
                             hidden=True, quiet=True, fast=False, secs=110)
    log = (ROOT / "_art/preview/bot" / label / "log.txt").read_text(errors="replace")
    states = re.findall(rf"\[HOSHI-INN\] {mid} ([\d -]+)", log)
    keys = re.findall(r"\[RT\] voice (-?\d+) @npc/hoshi_innkeeper", log)
    print(case, states, keys, flush=True)
    assert not late and "BOT finished" in log
    assert not any(s in log for s in ("Exception in thread", "BOT STUCK", "NOT set", "NOT reached", "HEAR CUT", "[RT] voice:"))
    assert keys == heard
    for k in set(heard):
        assert log.count("HEAR END " + k) == heard.count(k)
    start = f"0 17 {money} {0 if case in ('paid', 'short', 'room') else 3} 0"
    end = {"ordinary": "1 6 100 3 0", "room": "1 6 100 0 0", "paid": "0 17 0 3 0"}.get(case, start)
    assert states == [start] * len(times) + [end]
    if case == "paid":
        assert "HEAR END -2112742958" in log
    if case == "elsewhere":
        assert "Welcome, traveler." in log


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--engine":
        engine(sys.argv[2])
    else:
        unittest.main()
