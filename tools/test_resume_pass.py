import ast
import json
import os
import re
import tempfile
import unittest
from pathlib import Path


class ResumePassTest(unittest.TestCase):
    def test_save_in_page_does_not_insert_commands_into_page_list(self):
        source = (Path(__file__).parent / "gen_maps.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "resume_pass")
        save = {"cmd": "cmd_showui", "key": "menu_save"}
        move = {"cmd": "cmd_mapmove", "dest": {"mapid": "M140", "evid": 1}}
        pages = [{"trigger": 1, "cmdblock": [save]}, {"trigger": 1, "cmdblock": [move]}]
        scene = [{"cmd": "cmd_choices", "cmdblocks": [[save], []]}, move]
        maps = {"M445": {"event": {"#1#": {"page": pages}, "#2#": {"page": [
            {"trigger": 1, "cmdblock": scene}]}}}}
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, "plugin", "rokugan").mkdir(parents=True)
            namespace = {"json": json, "os": os, "re": re, "PROJ": directory, "RESUME": [],
                         "script": lambda code: {"cmd": "cmd_script", "code": code},
                         "write_text_locked": lambda path, text: Path(path).write_text(text, encoding="utf-8")}
            exec(compile(ast.Module(body=[function], type_ignores=[]), "gen_maps.py", "exec"), namespace)
            namespace["resume_pass"](maps)
            self.assertEqual(len(pages), 2)
            self.assertTrue(all("trigger" in page for page in pages))
            self.assertEqual([cmd["cmd"] for cmd in scene],
                             ["cmd_script", "cmd_choices", "cmd_script", "cmd_mapmove"])
            namespace["resume_pass"](maps)
            self.assertEqual(len(pages), 2)
            self.assertEqual([cmd["cmd"] for cmd in scene],
                             ["cmd_script", "cmd_choices", "cmd_script", "cmd_mapmove"])


if __name__ == "__main__":
    unittest.main()
