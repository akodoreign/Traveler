"""Read the play both before and after it has been performed."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
import io
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import checkpoint_objectives as cp
import gen_maps as g
from pack_voices import key

PROJ = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project"
PAGES = {"#3#": "G422", "#4#": "G423", "#6#": "G424"}
READINGS = "7495da0aec7c526fd652c8c89e76d70d5a081ee5111b793117300214e5f5285c"
VOICE = {
    "#3#": ["58649750"],
    "#4#": ["-2034021015"],
    "#6#": ["-693628151", "-219679557"],
}


def eligible(terms, flags):
    return all(t["op"] == "==" and flags[t["lvar"]] == t["rvar"] for t in terms or [])


def read_from(event, flags, leave=False):
    page = next(p for p in reversed(event["page"]) if eligible(p["reqs"], flags))
    q = list(page["cmdblock"])
    out, menus, counts = [], [], []
    while q:
        cmd = q.pop(0)
        name = cmd["cmd"]
        if name == "cmd_showmsg":
            out.append(cmd)
        elif name == "cmd_if":
            blocks = cmd["cmdblocks"]
            branch = 0 if eligible(cmd["reqs"], flags) else 1
            if branch < len(blocks):
                q[:0] = blocks[branch]
        elif name == "cmd_script":
            if cmd["code"] == "::rpgstage.searchpush = 0;":
                assert q[0]["lvar"] in PAGES.values()
                counts.append("clear")
                continue
            k = re.fullmatch(r'::rpgvar\["G1398"\] = (1235|0);', cmd["code"])
            assert k, cmd
            flags["G1398"] = int(k[1])
        elif name == "cmd_choices":
            menus.append((cmd["text0"], cmd["text1"]))
            if cmd["text0"] == "Rest and save.":
                assert flags["G1398"] == 1235 and flags["G424"]
                assert cmd["cmdblocks"][0][-1]["key"] == "menu_save"
                assert not cmd["cmdblocks"][1]
            else:
                q[:0] = cmd["cmdblocks"][int(leave)]
        else:
            assert name == "cmd_compute", cmd
            if cmd["op"] == "+=":
                assert cmd["lvar"] == "G421" and cmd["rvar"] == 1
                flags["G421"] += 1
            else:
                assert cmd["op"] == "=" and cmd["lvar"] in (*PAGES.values(), "G1227")
                flags[cmd["lvar"]] = cmd["rvar"]
            counts.append(cmd["lvar"])
    return out, menus, counts


class Lecterns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((PROJ / "data/map.json").read_bytes())["M233"]["event"]
        import falcon_read
        data = falcon_read.original({"event": data})["event"]
        cls.events = {k: data[k] for k in PAGES}
        cls.bindings = json.loads((PROJ / "resource/voice_en/index.json").read_bytes())["lines"]

    def test_readings(self):
        product_rows = product((False, True), repeat=8)
        for actor, reserve, tried, copy, performed, finished, credits, leave in product_rows:
            before = not (performed or finished or credits)
            for k, flag in PAGES.items():
                scene = int(flag[-1]) - 1
                goal = 220 if credits or finished else 239 if performed else 234
                flags = dict(G1321=actor, G1160=2 if reserve else 0, G420=True, G425=copy, G426=performed,
                             G434=finished, G1207=credits, G1227=goal, G1398=0, G421=2 + int(tried))
                flags[flag] = tried
                out, menus, counts = read_from(self.events[k], flags, leave)
                skipped = k == "#4#" and not tried and leave
                new = not tried and not skipped
                order = ["clear", flag, "G421"] if new else []
                advance = k == "#6#" and new and copy and before
                self.assertEqual(counts, order + (["G1227"] if advance else []))
                self.assertEqual(flags[flag], tried or new)
                self.assertEqual(flags["G421"], 2 + int(tried or new))
                self.assertEqual(flags["G1227"], 235 if advance else goal)
                self.assertEqual(flags["G1398"], 0)
                self.assertEqual(sum(m["text"].startswith(f"Scene {scene} - ") for m in out), int(not skipped))
                self.assertEqual(sum(m["text"].startswith("In the margin") for m in out), int(k == "#6#"))
                self.assertEqual(sum(m["text"].startswith("Objective:") for m in out), int(advance))
                active = [key(m["name"], m["text"]) for m in out if m["name"]]
                self.assertEqual(active, VOICE[k][:2 if before else 1] if actor and not skipped else [])
                self.assertTrue(all(x in self.bindings for x in active))
                self.assertEqual(sum("Rensei goes still" in m["text"] for m in out), int(actor and k == "#4#" and new))
                want = []
                if k == "#4#" and not tried:
                    label = "Watchful Falcon: read what the strokes hide." if actor else "Follow the brushstrokes."
                    want.append((label, "Leave it."))
                elif k == "#6#" and not tried:
                    want.append(("Rest and save.", "Not yet."))
                self.assertEqual(menus, want)

    def test_shelf_guard(self):
        s = dict(G420=False, G424=False)
        words, menus, edits = read_from(self.events["#6#"], s)
        self.assertEqual([v["text"] for v in words], ["A third lectern, behind shelf nine. The guardian stands in the way."])
        self.assertEqual((menus, edits), ([], []))

    def test_load_at_lectern(self):
        # resumeScene restarts after the save markers. The scene guard must
        # therefore live in the resumed tail, including for an old save.
        block = self.events["#6#"]["page"][1]["cmdblock"]
        i = block.index(cp.marker(1235))
        self.assertEqual(block[i+1]["cmd"], "cmd_choices")
        self.assertEqual(block[i+2], cp.marker(0))
        tail = block[i+3:]
        self.assertEqual(cp.continuation("M233", tail), 1235)
        self.assertIsNone(cp.continuation("M234", tail))
        for copy, rehearsal, done, clear in product((False, True), repeat=4):
            s = dict(G425=copy, G426=rehearsal, G434=done, G1207=clear, G1227=239)
            out, menus, writes = read_from({"page": [{"reqs": None, "cmdblock": tail}]}, s)
            go = copy and not (rehearsal or done or clear)
            self.assertEqual(s["G1227"], 235 if go else 239)
            self.assertEqual((len(out), menus, writes), (int(go), [], ["G1227"] if go else []))

    def test_regeneration(self):
        content = json.dumps(self.events, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(sha256(content.encode()).hexdigest(), READINGS)
        built = g.archives_3()[1].ev
        fresh = {k: deepcopy(built[k]) for k in PAGES}
        maps = {"M233": {"event": fresh}}
        original = Path(__file__).with_name("_objectives.json").read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "plugin/rokugan").mkdir(parents=True)
            registry = Path(tmp) / "_objectives.json"
            registry.write_bytes(original)
            with patch.object(g, "PROJ", tmp), patch.object(g, "HERE", tmp), \
                    patch.object(g, "RESUME", []), patch.object(g, "open", io.open, create=True):
                for _ in range(2):
                    g.objective_pass(maps)
                    g.resume_pass(maps)
                    self.assertEqual(cp.apply(maps), {1235: "M233"})
                    self.assertEqual(json.loads(registry.read_bytes()), json.loads(original))
                    self.assertEqual(fresh, self.events)


if __name__ == "__main__":
    unittest.main()
