"""Check both Egg Cave guards. Use --engine to capture each visit and --check to verify the logs."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

from pack_voices import key


ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT / "_tools/rpgcobo-tool/project"
VO = PROJECT / "resource/voice_en"
NAME = "Nezumi Warrior"
GUARDS = {
    "nest": ("M130", 12, "G041", 7, "nest_guard", "488323917", "-1707706881"),
    "armour": ("M132", 10, "G044", 9, "armour_guard", "1059645080", "246305120"),
}


def load(path):
    return json.loads(path.read_bytes())


def messages(data):
    if isinstance(data, dict):
        if data.get("cmd") == "cmd_showmsg":
            yield data
        for value in data.values():
            yield from messages(value)
    elif isinstance(data, list):
        for value in data:
            yield from messages(value)


class Guards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.world = load(PROJECT / "data/map.json")
        cls.routes = load(VO / "events.json")
        cls.index = load(VO / "index.json")["lines"]

    def test_two_patrols(self):
        for mid, trigger, flag, battle, role, original, scoped in GUARDS.values():
            events = self.world[mid]["event"]
            contact = events[f"#{trigger}#"]
            self.assertEqual(contact["mdlid"], "CE000")
            first = events[f"#{trigger - 3}#"]
            soldiers = [events[f"#{i}#"] for i in range(trigger - 3, trigger)]
            self.assertEqual(len({tuple(e["pos"]) for e in soldiers}), 3)
            self.assertEqual(first["pos"][2], min(e["pos"][2] for e in soldiers))
            unmet = [{"lvar": flag, "op": "==", "rvar": False}]
            for soldier in soldiers:
                self.assertEqual((soldier["mdlid"], soldier["reqs0"]), ("EP101", unmet))
            page, = contact["page"]
            self.assertEqual(page["trigger"], 5)
            condition, = page["cmdblock"]
            self.assertEqual((condition["cmd"], condition["reqs"]), ("cmd_if", unmet))
            block, = condition["cmdblocks"]
            self.assertEqual((block[0]["lvar"], block[0]["rvar"]), (flag, True))
            self.assertEqual((block[-1]["cmd"], block[-1]["gid"]), ("cmd_battle1", battle))
            guard, = [msg for msg in messages(block) if msg["name"] == NAME]
            self.assertEqual(guard["emo"], "determined")
            self.assertEqual(key(NAME, guard["text"]), original)
            self.assertEqual(key(NAME, guard["text"], npc_id=role), scoped)
            self.assertEqual(self.routes[mid][str(trigger)]["0"], {NAME: role})

    def test_identity_and_art(self):
        guard_roles = {r[4] for r in GUARDS.values()}
        self.assertEqual(len(guard_roles), 2)
        routed = [(m, e, p, n, a) for m, events in self.routes.items() for e, pages in events.items()
                  for p, speakers in pages.items() for n, a in speakers.items() if a in guard_roles or n == NAME]
        self.assertCountEqual(routed, [(r[0], str(r[1]), "0", NAME, r[4]) for r in GUARDS.values()])
        appearances = [(m, e, p) for m, area in self.world.items() for e, ev in area.get("event", {}).items()
                       for p, page in enumerate(ev.get("page", [])) for msg in messages(page) if msg.get("name") == NAME]
        self.assertCountEqual(appearances, [("M130", "#12#", 0), ("M132", "#10#", 0)])
        self.assertTrue((PROJECT / "resource/bust/npc_nezumi_warrior/neutral.png").is_file())
        data = (PROJECT / "plugin/rokugan/RokuganBustData.sk").read_text(encoding="utf-8")
        self.assertIn('["Nezumi Warrior"] = "npc_nezumi_warrior",', data)
        for name in ("Squeak", "Tk'ria", "Hiruma Natsuko"):
            for role in guard_roles:
                with self.assertRaises(ValueError):
                    key(name, "Crab go back! Big-man busy!", npc_id=role)

    def test_source(self):
        import gen_maps
        acting = load(ROOT / "tools/bust_emotions.json")
        for mid, trigger, *rest in GUARDS.values():
            event = f"#{trigger}#"
            generated = gen_maps.make(mid)[1].ev[event]
            expected, = [msg for msg in messages(generated) if msg.get("name") == NAME]
            actual, = [msg for msg in messages(self.world[mid]["event"][event]) if msg.get("name") == NAME]
            self.assertEqual(expected, actual)
            self.assertEqual(acting[NAME + "\t" + actual["text"]], actual["emo"])

    def test_pack(self):
        self.assertEqual({k for k, data in self.index.items() if data[0] == 66}, {r[6] for r in GUARDS.values()})
        self.assertEqual(self.index["488323917"], [5, 43727555, 27374])
        self.assertEqual(self.index["1059645080"], [5, 43397176, 19316])
        pack = (VO / "voice66.pak").read_bytes()
        self.assertEqual(sha256(pack).hexdigest(), "200f953cb8a562dec1c5a553d417527f88e24a5185b53edd39982e7f504e31c2")
        offset = 0
        for row in GUARDS.values():
            _, start, size = self.index[row[6]]
            self.assertEqual(start, offset)
            ogg = pack[start:start+size]
            self.assertEqual(ogg[28:35], b"\x01vorbis")
            self.assertEqual(int.from_bytes(ogg[40:44], "little"), 24000)
            offset += size
        self.assertEqual(len(pack), offset)


def engine(case, check):
    kind, _, revisit = case.partition("_")
    mid, _, flag, _, _, _, cue = GUARDS[kind]
    x = 65 if kind == "nest" else 61
    name = "nezumi_guard_" + case
    flags = "G100,G101,G011,G012,G013,G014,G015,G021,G022,G024,G040,G057,G058"
    if kind == "armour":
        flags += ",G041,G042,G043"
    if revisit:
        flags += "," + flag
    if not check:
        import playbot
        steps = ["wait 2000", f"goto {x}.5 30.5 2350", "until " + flag + " 11000", "wait 490",
                 "shot " + name + "_scene", "wait " + ("2200" if revisit else "16400"), "vars G041 G044"]
        _, late = playbot.launch(name, mid, x-3, 28, steps, lead="P100", lv="27", vars_=flags,
                                 hidden=True, quiet=True, fast=False, secs=145, extra=["hear", "tank"])
        assert not late, case
    out = ROOT / "_art/preview/bot" / name
    log = (out / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and (out / (name + "_scene.png")).is_file()
    assert "BOT var " + flag + " = true" in log
    assert not any(word in log for word in ("AN ERROR", " threw ", "NOT set", "[RT] voice:", "missing scene actor"))
    keys = {key for r in GUARDS.values() for key in r[5:]}
    for tag in ("SAY", "END", "CUT"):
        seen = [k for k in re.findall(r"HEAR " + tag + r" (-?\d+)", log) if k in keys]
        assert seen == ([] if revisit or tag == "CUT" else [cue]), (case, tag, seen)
    print(case, "complete")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--check"]):
        for case in sys.argv[2:] or ("nest", "armour", "nest_back", "armour_back"):
            engine(case, sys.argv[1] == "--check")
    else:
        unittest.main()
