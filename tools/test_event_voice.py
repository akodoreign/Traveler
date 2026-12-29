"""Run with --engine to also exercise both Runner scenes at normal playback speed."""
import json
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

from pack_voices import key

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
VO = PROJECT / "resource/voice_en"
SCENES = {"M101": (31, "kaiu_runner", 1), "M205": (4, "green_ronin_runner", 2)}
TITLE = "Iuchi Water-Shugenja"
PAY = "Coin first, Ide-sama."


def keys_for(area, maps):
    event, actor, count = SCENES[area]
    commands = maps[area]["event"][f"#{event}#"]["page"][0]["cmdblock"][0]["cmdblocks"][0]
    texts = [cmd["text"] for cmd in commands if cmd["cmd"] == "cmd_showmsg" and cmd.get("name") == "Runner"]
    assert len(texts) == count
    return [key("Runner", text, npc_id=actor) for text in texts]


class EventVoices(unittest.TestCase):
    def test_actors(self):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        actors = json.loads((VO / "events.json").read_bytes())
        index = json.loads((VO / "index.json").read_bytes())["lines"]
        seen = set()
        for area, (event, actor, _) in SCENES.items():
            self.assertEqual(actors[area][str(event)]["0"]["Runner"], actor)
            for k in keys_for(area, maps):
                n, start, size = index[k]
                self.assertNotIn((n, start, size), seen)
                seen.add((n, start, size))
                with (VO / f"voice{n:02}.pak").open("rb") as f:
                    f.seek(start)
                    clip = f.read(size)
                self.assertTrue(clip.startswith(b"OggS") and len(clip) == size)

    def test_fishwife_identity_is_local_to_hoshi(self):
        maps = json.loads((PROJECT / "data/map.json").read_bytes())
        actors = json.loads((VO / "events.json").read_bytes())
        index = json.loads((VO / "index.json").read_bytes())["lines"]

        def dialogue(node):
            if isinstance(node, dict):
                if node.get("cmd") == "cmd_showmsg" and node.get("name") == "Fishwife":
                    yield node["text"]
                for child in node.values():
                    yield from dialogue(child)
            elif isinstance(node, list):
                for child in node:
                    yield from dialogue(child)

        hoshi = "hoshi_fishwife"
        scoped = set()
        others = set()
        for mid, event, count in [("M103", "6", 5), ("M220", "4", 3), ("M304", "12", 5)]:
            pages = maps[mid]["event"][f"#{event}#"]["page"]
            routes = actors.get(mid, {}).get(event, {})
            if mid == "M220":
                lead, visitor = pages
                self.assertEqual(visitor["reqs"], [{"lvar": "G1321", "op": "==", "rvar": False}])
                original, alternate = list(dialogue(lead)), list(dialogue(visitor))
                self.assertEqual((len(original), len(alternate)), (count, count))
                self.assertEqual(original[::2], alternate[::2])
                self.assertNotEqual(original[1], alternate[1])
            else:
                self.assertEqual(len(list(dialogue(pages))), count)
            for i, page in enumerate(pages):
                actor = routes.get(str(i), {}).get("Fishwife")
                self.assertEqual(actor, hoshi if mid == "M103" else None)
                for text in dialogue(page):
                    if mid == "M220" and i == 1 and text == alternate[1]:
                        self.assertEqual(key("Fishwife", text, npc_id=actor), "743105208")
                        if "743105208" not in index:
                            continue
                    entry = tuple(index[key("Fishwife", text, npc_id=actor)])
                    (scoped if actor else others).add(entry)
        self.assertEqual(len(scoped), 5)
        self.assertFalse(scoped & others)

    def test_quarry_ambient_speakers(self):
        area = json.loads((PROJECT / "data/map.json").read_bytes())["M104"]["event"]
        routes = json.loads((VO / "events.json").read_bytes())["M104"]
        index = json.loads((VO / "index.json").read_bytes())["lines"]
        plugin = (PROJECT / "plugin/rokugan/RokuganVoice.sk").read_text(encoding="utf-8")
        clips = set()
        for eid, model, title, actor in (
            (5, "EP343", "Hidden One", "quarry_hidden_sword"),
            (6, "EP344", "Hidden One", "quarry_hidden_staff"),
            (9, "EP347", "Town guard", "quarry_guard_weather"),
            (10, "EP347", "Town guard", "quarry_guard_tents"),
        ):
            event = area[f"#{eid}#"]
            self.assertEqual((event["role"], event["mdlid"]), ("villager", model))
            self.assertEqual(routes[str(eid)]["0"], {title: actor})
            line = event["msg"]
            self.assertRegex(plugin, re.escape(actor) + r"\s*=\s*\{[^}]*text\s*=\s*" + re.escape(json.dumps(line)))
            n, start, size = index[key(title, line, npc_id=actor)]
            clips.add((n, start, size))
            with (VO / f"voice{n:02}.pak").open("rb") as f:
                f.seek(start)
                data = f.read(size)
                self.assertTrue(data.startswith(b"OggS") and len(data) == size)
        self.assertEqual(len(clips), 4)

    def test_distinct_keys(self):
        text = "A message for you."
        keys = {key("Runner", text)}
        for _, actor, _ in SCENES.values():
            k = key("Runner", text, npc_id=actor)
            self.assertEqual(k, key("Runner (bowing)", text, npc_id=actor))
            self.assertEqual(k, key("@npc/" + actor, text))
            keys.add(k)
        self.assertEqual(len(keys), 3)
        self.assertEqual(key(TITLE, PAY, 55), key("@hire/55/" + TITLE, PAY))
        self.assertNotEqual(key(TITLE, PAY, 55), key(TITLE, PAY, 61))
        with self.assertRaises(ValueError):
            key("Hiruma Natsuko", text, npc_id="kaiu_runner")
        with self.assertRaises(ValueError):
            key("Runner", text, hire_id=1, npc_id="kaiu_runner")


def engine(only=None):
    import playbot
    probe = str(Path(__file__).resolve().with_suffix(".sk"))
    maps = json.loads((PROJECT / "data/map.json").read_bytes())
    for area, (pos, x, z, lead) in {
        "M101": ("[30.0,3.0,9.5,0.0]", 60, 19, "P100"),
        "M205": ("[23.75,2.0,10.3,0.0]", 47.5, 20.6, "P101"),
    }.items():
        if only and area != only:
            continue
        label = "runner_voice_" + area
        with patch.object(playbot, "start_pos", return_value=pos):
            _, late = playbot.launch(label, area, x, z, ["wait 2300", "evalf " + probe, "wait 1400",
                "shot " + label, "wait 16000", "pos"], vars_="G054=true,G341=true" + (",G312=true,G311=true" if area == "M205" else ""), lead=lead,
                lv="6", hidden=True, quiet=True, fast=False, extra=["hear"], secs=90)
        log = (ROOT / "_art/preview/bot" / label / "log.txt").read_text(errors="replace")
        assert not late and "BOT finished" in log and "Exception in thread" not in log
        assert "[RT] voice:" not in log and "[RT] voice routes:" not in log
        _, actor, count = SCENES[area]
        assert f"[EVENTVOICE] @npc/{actor} Hiruma Natsuko Runner Runner" in log
        for n in (55, 61):
            assert log.count(f"[EVENTVOICE] hire {n} {key(TITLE, PAY, n)} Ide Tamotsu") == 2
        assert log.count(f"[EVENTVOICE] closed {count}") == 1
        hits = re.findall(r"\[RT\] voice (-?\d+) (@npc/\w+)", log)
        assert hits == [(k, "@npc/" + actor) for k in keys_for(area, maps)], (area, hits)
        for k, _ in hits:
            assert "HEAR END " + k in log and "HEAR CUT " + k not in log
        print("Confirmed", actor, count, "full takes", flush=True)


if __name__ == "__main__":
    if "--engine" in sys.argv:
        if len(sys.argv) > 2 and sys.argv[2] not in SCENES:
            raise SystemExit("Use --engine followed by M101 or M205, or omit the map for both")
        engine(sys.argv[2] if len(sys.argv) > 2 else None)
    else:
        unittest.main()
