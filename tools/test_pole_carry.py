"""Offline pole carry regression. Run using the human_fit Python environment.

To rebuild once from the stock v295 motion_pole.mot, build cpp/pole_pose.cpp
with the project's C++20 motion tools. Run pole_pose stock.mot output.mot
then run this script with --compare stock.mot output.mot before deployment.
"""
import argparse
import re
import unittest

import numpy as np

import human_fit as hf
import motfile

BANK = "native_chara/motion_pole"
CARRY = np.r_[0:176, 384:560, 664:808, 848:1576]
BOW = set(np.r_[760:808, 1152:1176, 1208:1232])


def measure(parts):
    # Decode the same signed bone scales and local spaces used for fitting
    # the clothes. In this rig X is forward, Y is up, N is the carrying arm.
    world = {}
    names = {}
    for part in parts:
        assert part["start"] == 0 and len(part["keys"]) == 1689
        pose = np.array([hf.matrix(part["keys"][i]) for i in CARRY])
        if part["parent"] >= 0:
            pose = pose @ world[part["parent"]]
        world[part["id"]] = names[part["name"]] = pose

    def pos(name):
        return names[name][:, 3, :3]

    def unit(v):
        return v / np.linalg.norm(v, axis=1)[:, None]

    upper = pos("foreN") - pos("upperN")
    fore = pos("handN") - pos("foreN")
    # Signed bend in profile. An unsigned 3-D angle alone also accepts a
    # reversed elbow, especially when the sleeve conceals the upper arm.
    bend = upper[:, 0]*fore[:, 1] - upper[:, 1]*fore[:, 0]
    shaft = unit(names["weapon"][:, 1, :3])
    thumb = pos("thumbN2")
    distance = np.linalg.norm(np.cross(thumb-pos("weapon"), shaft), axis=1)
    wrist = np.sum(unit(fore)*unit(names["handN"][:, 1, :3]), axis=1)
    return {
        "bend": bend, "rise": fore[:, 1], "reach": fore[:, 0],
        "thumb": np.sum((thumb-pos("littleN1"))*shaft, axis=1),
        "radius": distance, "wrist": np.rad2deg(np.arccos(np.clip(wrist, -1, 1))),
        "tip": pos("weapon") - shaft*56.40,
    }


class PoleCarry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sample = measure(hf.motion(BANK))

    def test_carry(self):
        for name in ("bend", "reach", "rise", "thumb"):
            values = self.sample[name]
            self.assertGreater(values.min(), 0., (name, CARRY[values.argmin()]))
        self.assertLess(self.sample["wrist"].max(), 12.)
        self.assertLess(self.sample["radius"].max(), 1.7)
        self.assertGreater(self.sample["radius"].min(), 1.)

    def test_longest_pole(self):
        tip = self.sample["tip"]
        self.assertGreater(tip[:, 1].min(), 0.)
        # No foot-level sliding while standing in any of the three directions.
        for start in (0, 896, 992):
            section = tip[(CARRY >= start) & (CARRY < start + (64 if start == 0 else 32))]
            self.assertLess(np.ptp(section, axis=0).max(), .05)
            self.assertLess(section[:, 1].max(), .5)


def compare(src, out):
    before, after = motfile.load(src), motfile.load(out)
    assert before["customs"] == after["customs"]
    assert len(before["parts"]) == len(after["parts"]) == 66
    carry = set(CARRY)
    for a, b in zip(before["parts"], after["parts"]):
        for key in a.keys() - {"keys"}:
            np.testing.assert_array_equal(a[key], b[key])
        name = a["name"]
        assert len(a["keys"]) == len(b["keys"]) == 1689
        for i, (x, y) in enumerate(zip(a["keys"], b["keys"])):
            if x == y:
                continue
            assert i in carry and x["s"] == y["s"], (name, i)
            assert name == "weapon" or x["p"] == y["p"], (name, i)
            if name not in {"upperN", "foreN", "handN", "weapon"}:
                assert i in BOW and re.fullmatch(r"(thumb|index|middle|ring|little)N[123]", name), (name, i)
    print("All 465 protected keys, rig metadata, scales and unrelated channels unchanged.")
    for m in (before, after):
        x = measure(m["parts"])
        print("Reversed elbows", int(np.sum(x["bend"] < 0)), "of", len(CARRY))
        for key, arr in x.items():
            if key == "tip":
                arr = arr[:, 1]
            print(key, round(arr.min(), 4), round(arr.max(), 4))
    p = PoleCarry()
    p.sample = x
    p.test_carry()
    p.test_longest_pole()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compare", nargs=2, metavar=("OLD", "NEW"))
    args, rest = parser.parse_known_args()
    if args.compare:
        compare(*args.compare)
    else:
        unittest.main(argv=[__file__, *rest])
