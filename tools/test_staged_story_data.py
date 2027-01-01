"""Integration checks for recovered story scenes in the installed map data."""

import json
import re
import unittest
from pathlib import Path


DATA = Path(__file__).resolve().parents[1] / "_tools" / "rpgcobo-tool" / "project" / "data"


def walk(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


class StagedStoryDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.maps = json.loads((DATA / "map.json").read_bytes())
        cls.variables = json.loads((DATA / "gvar.json").read_bytes())

    def test_scenes_set_their_completion_flags_in_installed_events(self):
        scenes = (
            ("M147", "a pair of woman's sandals", "G1664"),
            ("M205", "Behind the village shrine, under the old cedar", "G1670"),
            ("M245", "The barracks, the morning after the binding", "G1668"),
            ("M274", "The camp shrine, late. The river talks", "G1674"),
            ("M281", "The inner garden, the evening after the binding", "G1675"),
            ("M314", "Dusk on Tortoise beach. Togashi Yosai", "G1672"),
            ("M408", "Night in the siege camp. Up in the tunnel", "G1673"),
            ("M412", "Tamotsu kneels beside the old man", "G1669"),
            ("M439", "Late, at Ume-baa's hearth", "G1671"),
            ("M529", "I would so like to read them", "G1678"),
            ("M588", "Six nights ago. Kyuden Bayushi", "G1667"),
        )
        for map_id, text, flag in scenes:
            with self.subTest(map=map_id, flag=flag):
                matches = [event for event in self.maps[map_id]["event"].values()
                           if text in json.dumps(event, ensure_ascii=False)]
                self.assertEqual(len(matches), 1)
                self.assertIn(flag, self.variables)
                self.assertTrue(any(c.get("cmd") == "cmd_compute" and c.get("lvar") == flag
                                    and c.get("rvar") is True for c in walk(matches[0])))

    def test_shrine_event_ids_survive_a_fresh_build(self):
        import gen_maps
        import shrine_lantern
        import shrine_vigil

        events = gen_maps.make("M147")[1].ev
        installed = self.maps["M147"]["event"]
        self.assertEqual(set(events), set(installed))
        for key, event in events.items():
            with self.subTest(event=key):
                for field in ("pos", "mdlid", "role", "reqs0"):
                    self.assertEqual(event.get(field), installed[key].get(field))
        rebuild = {"M147": {"event": events}}
        for _ in range(2):
            shrine_vigil.stage(rebuild)
            shrine_lantern.stage(rebuild)
            for key in ("#8#", "#81#", "#82#", "#83#", "#84#"):
                self.assertEqual(events[key], installed[key], key)

    def test_hearing_before_and_after_dialogue_pass(self):
        import apply_dialog_fixes
        import gen_maps
        import stage_quests
        import winter_hearing

        installed = self.maps["M504"]["event"]["#22#"]
        for stamped in (True, False):
            with self.subTest(stamped=stamped):
                event = gen_maps.make("M504")[1].ev["#22#"]
                room = {"event": {"#22#": event}}
                maps = {"M504": room}
                objective = dict(cmd="cmd_compute", lvar="G1227", op="=", rvar=231, desc="RT objective")
                if stamped:
                    winter_hearing.body(room).insert(-1, objective)
                stage_quests.stage_winter_court(maps)
                first = json.dumps(event)
                apply_dialog_fixes.apply_edits(maps, apply_dialog_fixes.FIXES)
                stage_quests.stage_winter_court(maps)
                self.assertEqual(json.dumps(event), first)
                if not stamped:
                    winter_hearing.body(room).insert(-1, objective)
                self.assertEqual(event, installed)

    def test_wall_watch_through_leave_orders(self):
        from copy import deepcopy
        import apply_dialog_fixes
        import apply_script_edits
        import gen_maps
        import tomoe_report
        import wall_watch

        moods = json.loads(Path(__file__).with_name("bust_emotions.json").read_bytes())
        changes = json.loads(Path(apply_script_edits.TABLE).read_bytes())
        for mid, key, module in (("M100", "#5#", wall_watch), ("M110", "#3#", tomoe_report)):
            with self.subTest(mid=mid):
                room = {"event": gen_maps.make(mid)[1].ev}
                event = room["event"][key]
                maps = {mid: room}
                raw = deepcopy(room)
                module.stage(maps)
                self.assertEqual(module.original(room, mid), raw)
                apply_dialog_fixes.apply_edits(maps, apply_dialog_fixes.FIXES)
                edits = [r for r in changes if r["map"] == mid and r["ev"] == key]
                self.assertFalse(apply_script_edits.apply(maps, edits)[2])
                body = event["page"][1]["cmdblock"][0]["cmdblocks"][0]
                for c in body:
                    if c["cmd"] != "cmd_showmsg":
                        continue
                    tag = c.get("emo") or moods.get(c["name"] + "\t" + c["text"])
                    if tag:
                        c["emo"] = tag
                        c["text"] = c["text"].removeprefix("[" + tag + "] ")
                if mid == "M110":
                    obj, = [i for i, c in enumerate(body) if c.get("text", "").startswith("Objective:")]
                    body.insert(obj + 1, dict(cmd="cmd_compute", desc="RT objective", lvar="G1227", op="=", rvar=8))
                first = deepcopy(room)
                module.stage(maps)
                self.assertEqual(room, first)
                self.assertEqual(event["page"][1], self.maps[mid]["event"][key]["page"][1])

    def test_hida_lesson_and_hachiman_rites(self):
        from copy import deepcopy
        import apply_dialog_fixes
        import dojo_lesson
        import gen_maps
        import hachiman_rites

        for mid, key, module in (("M164", "#2#", dojo_lesson), ("M141", "#19#", hachiman_rites)):
            with self.subTest(mid=mid):
                event = gen_maps.make(mid)[1].ev[key]
                room = {"event": {key: event}}
                maps = {mid: room}
                # The authored altar still uses the old Taint wording. The
                # installed event already has the revised prompt and voice line.
                module.stage(maps)
                self.assertEqual(module.original(room, mid)["event"][key],
                                 module.original(self.maps[mid], mid)["event"][key])
                apply_dialog_fixes.apply_edits(maps, apply_dialog_fixes.FIXES)
                first = deepcopy(room)
                module.stage(maps)
                self.assertEqual(first, room)
                self.assertEqual(room["event"][key], self.maps[mid]["event"][key])

    def test_filed_chains_through_the_verdict(self):
        from copy import deepcopy
        import apply_dialog_fixes
        import shutil
        import tempfile
        from unittest.mock import patch
        import filed_chains
        import gen_maps
        import winter_verdict

        for mid, key, module in (("M150", "#5#", filed_chains), ("M504", "#23#", winter_verdict)):
            with self.subTest(mid=mid):
                events = gen_maps.make(mid)[1].ev
                keys = ("#2#", "#3#", "#4#", key) if mid == "M150" else (key,)
                room = {"event": {k: events[k] for k in keys}}
                maps = {mid: room}
                raw = deepcopy(room)
                module.stage(maps)
                self.assertEqual(module.original(room, mid), raw)
                apply_dialog_fixes.apply_edits(maps, apply_dialog_fixes.FIXES)
                if mid == "M504":
                    with tempfile.TemporaryDirectory() as root, patch.object(gen_maps, "HERE", root), \
                            patch.object(gen_maps, "PROJ", root):
                        (Path(root) / "plugin/rokugan").mkdir(parents=True)
                        shutil.copyfile(Path(__file__).with_name("_objectives.json"), Path(root) / "_objectives.json")
                        gen_maps.objective_pass(maps)
                    for road in ("M140", "M148", "M149"):
                        maps[road] = {"name": self.maps[road]["name"]}
                    gen_maps.ladder_hint_pass(maps)
                first = deepcopy(room)
                module.stage(maps)
                self.assertEqual(first, room)
                self.assertEqual(room["event"][key], self.maps[mid]["event"][key])

    def test_barracks_and_donjon_survive_rebuilding_their_maps(self):
        from copy import deepcopy
        import apply_dialog_fixes
        import castle_after
        import donjon_trail
        import field_sumai
        import gen_maps
        import quick_throw

        for mid, slots in (("M535", (10, 87)), ("M148", (3, 4)), ("M149", (3, 4))):
            with self.subTest(mid=mid):
                events = gen_maps.make(mid)[1].ev
                room = {"event": {f"#{i}#": events[f"#{i}#"] for i in slots}}
                maps = {mid: room}
                castle_after.guard_siege(maps)
                if mid == "M535":
                    for event in room["event"].values():
                        self.assertEqual(field_sumai.upgrade(event["page"][0]["cmdblock"]), 1)
                module = quick_throw if mid == "M535" else donjon_trail
                before = deepcopy(room)
                module.stage(maps)
                self.assertEqual(module.original(room, mid), before)
                apply_dialog_fixes.apply_edits(maps, apply_dialog_fixes.FIXES)
                first = deepcopy(room)
                module.stage(maps)
                self.assertEqual(first, room)
                for key, event in room["event"].items():
                    installed = deepcopy(self.maps[mid]["event"][key])
                    # The expression pass and HUD objective pass run after staging.
                    spoken = [n for n in walk(event) if n.get("cmd") == "cmd_showmsg"]
                    voiced = [n for n in walk(installed) if n.get("cmd") == "cmd_showmsg"]
                    for line, final in zip(spoken, voiced, strict=True):
                        if "emo" not in line:
                            final.pop("emo", None)
                    if mid == "M535":
                        menu = installed["page"][0]["cmdblock"][-1]
                        for arm in menu["cmdblocks"][:2]:
                            result, = [block for cmd in walk(arm) for block in cmd.get("cmdblocks", [])
                                       if block and block[-1].get("lvar") == "G1227"]
                            self.assertEqual(result.pop(), dict(cmd="cmd_compute", lvar="G1227", op="=",
                                                                rvar=232, desc="RT objective"))
                    self.assertEqual(event, installed)

    def test_story_map_variables_are_registered(self):
        map_ids = ("M101", "M147", "M205", "M210", "M245", "M274", "M275", "M281", "M296",
                   "M297", "M314", "M322", "M370", "M379", "M408", "M412", "M439", "M444",
                   "M445", "M529", "M588", "M653")
        for map_id in map_ids:
            with self.subTest(map=map_id):
                used = set(re.findall(r'"(G\d{3,4})"', json.dumps(self.maps[map_id])))
                self.assertFalse(used - self.variables.keys())

    def test_tribunal_contains_both_guest_entries(self):
        scripts = [c.get("code", "") for c in walk(self.maps["M370"]) if c.get("cmd") == "cmd_script"]
        for traveler in ("P105", "P106"):
            with self.subTest(traveler=traveler):
                self.assertTrue(any("crossJoin" in code and traveler in code for code in scripts))


if __name__ == "__main__":
    unittest.main()
