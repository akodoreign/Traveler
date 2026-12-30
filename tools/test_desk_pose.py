"""Check the actual packed desk motions at both reading and handoff frames."""
import unittest

import numpy as np

import karo_script
import phoenix_brush
import riverside_lamp
import seal_report
from drop_soup_motion import local_matrix
from valley_hands import rig


class DeskPose(unittest.TestCase):
    def test_page_clearance(self):
        # Page heights relative to each actor's floor, in metres.
        for name, scales, page in (
            ("bank_evidence", [riverside_lamp.RIG], .4435),
            ("office_write", [karo_script.SCALE], .4553),
            ("report_twice", [seal_report.SCALE], .529),
            ("phoenix_shade_leaf", phoenix_brush.DRESS, .346),
        ):
            with self.subTest(name=name):
                parts = rig("native_environment/" + name)
                head = next(b for b in parts if b["name"] == "head")
                inverse = np.linalg.inv(head["bind"])
                frames = len(head["keys"])
                self.assertGreater(frames, 0)
                self.assertEqual(frames % len(scales), 0)
                for frame in range(frames):
                    scale = scales[frame // (frames // len(scales))]
                    world = {}
                    for b in parts:
                        world[b["id"]] = local_matrix(b["keys"][frame]) @ world.get(b["parent"], np.eye(4))
                    # Nose proxy in the town rig's local head axes.
                    m = world[head["id"]]
                    nose = np.array([8., 5., 0.]) @ (inverse @ m)[:3, :3] + m[3, :3]
                    self.assertGreater(nose[1] * scale[1] - page, .20, (name, frame))
