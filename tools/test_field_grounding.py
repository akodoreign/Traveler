"""Check the field leader, stair landings and the two stage transitions.

Run without arguments for offline checks or with --engine [case ...] in a test checkout.
"""
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
GAME = ROOT / "_tools/rpgcobo-tool"
PLUGIN = GAME / "project/plugin/rokugan"
CASES = ["slope", "P100road", *(f"P10{i}" for i in range(8)),
         "P102wood", "P104wood", "stairs", "kabuki", "dance"]


class FieldGrounding(unittest.TestCase):
    def test_sphere_and_visual(self):
        script = (PLUGIN / "RokuganNativeChara.sk").read_text(encoding="utf8")
        self.assertIn("fieldSphereRadius = 0.4;", script)
        self.assertIn("b3Shape.createSphere( fieldSphereRadius)", script)
        body = script.split("function seatFieldRig(){", 1)[1].split("\n\t}", 1)[0]
        for guard in ("fieldSupport != 0.0", "!nativeBody", "pivot", "event",
                      '::rpgstage["player3d"] != this', '::rpgstage["battle"]'):
            self.assertIn(guard, body)
        self.assertIn("fieldSupport = fieldSphereRadius", body)
        self.assertIn("nativeBody.pos.y -= fieldSupport", body)
        self.assertNotIn("b3body", body)
        self.assertNotIn("groundTest", body)

    def test_stage_already_supplies_floor(self):
        script = (PLUGIN / "RokuganKabukiStaging.sk").read_text(encoding="utf8")
        self.assertLess(script.index("principal.seatFieldRig()"),
                        script.index("state.leadVisualBase = Vector3D("))
        self.assertIn('floor - actor.pos.y + (actor["fieldSupport"] ?? 0.0)', script)
        self.assertIn("nativeBody.pos( state.leadVisualBase)", script)


def sample(line):
    return {key: float(value) for key, value in re.findall(r"([a-zA-Z]+)=(-?[0-9]+[.][0-9]+)", line)}


def exercise(case):
    import playbot
    assert case in CASES
    name = "field_grounding_" + case
    ray = "evalf ../../tools/test_field_grounding.sk"
    leader = case[:4] if case.startswith("P") else {"kabuki": "P101", "stairs": "P103"}.get(case, "P100")
    if case == "slope":
        mid, pos = "M431", "[24.25,2.00,10.50,0.0]"
        steps = ["wait 1810", ray]
        for i, x in enumerate([52, 53.6, 55.7, 57, 54.7, 52, 49]):
            steps += [f"goto {x} 21 7100", "wait 470", "pos", ray, f"shot {name}_{i}"]
    elif case == "stairs":
        mid, pos = "M511", "[45.5,5.00,19.5,0.0]"
        steps = ["wait 2100", ray]
        for i, z in enumerate([48, 50.5, 52.4, 53.6, 55.4, 56.4]):
            steps += [f"goto 91 {z} 7500", "wait 510", "pos", ray, f"shot {name}_{i}"]
        steps += ["goto 91 58 8800", "untilmap M512 23300", "wait 1810", ray]
    elif case in ("kabuki", "dance"):
        mid, pos = ("M555", "[37,2.50,29.5,0]") if case == "kabuki" else ("M501", "[26,5.50,12.5,0]")
        steps = ["wait 2100", ray, "evalf ../../tools/test_stage_effects.sk", "wait 1130", ray]
    elif case == "P100road":
        mid, pos = "M140", "[36.5,2.4,9.5,0.0]"
        steps = ["wait 2450", ray, "hold space 88", ray, f"shot {name}_jump", "wait 1580", ray,
                 "hold right 390", "wait 1010", ray]
    else:
        mid, pos = ("M511", "[18.0,5.00,18.0,0.0]") if case.endswith("wood") else ("M811", "[23.25,0.90,20.25,0.0]")
        steps = ["wait 1900", ray]
    steps += [f"shot {name}_end", "wait 670"]
    assert Path(playbot.TOOL).resolve() == GAME.resolve()
    assert not any((GAME / "savedata").glob("save*.bin"))
    with patch.object(playbot, "start_pos", return_value=pos):
        _, late = playbot._launch(name, mid, 46, 40, steps, lead=leader, lv="27",
                                  extra=["encinc 0"] if case == "slope" else [],
                                  quiet=True, hidden=True, secs=165)
    log = (ROOT / "_art/preview/bot" / name / "log.txt").read_text(errors="replace")
    assert not late and "BOT finished" in log
    assert (ROOT / "_art/preview/bot" / name / (name + "_end.png")).is_file()
    assert not any(t in log for t in ("BOT STUCK", "NOT reached", "AN ERROR", " threw ",
                                      "Exception in thread", "compile error", "VFX TEST FAIL"))
    leads = [sample(line) for line in log.splitlines() if "[RT TERRAIN] lead" in line]
    events = [sample(line) for line in log.splitlines() if "[RT TERRAIN] event" in line]
    assert leads and all(abs((p["actor"] - p["model"]) - .4) < .001 for p in leads)
    if case == "slope":
        assert len(leads) == 8 and "BOT done M431" in log
        assert abs(leads[0]["model"] - leads[-1]["model"]) < .01
        assert max(p["model"] for p in leads) > leads[0]["model"] + .45
    elif case == "stairs":
        assert "BOT done M512" in log and len(leads) == 8
        # A higher tread can support the sphere ahead of the vertical ray.
        assert all(abs(p["model"] - p["hit"]) < .083 for p in leads)
    elif case in ("kabuki", "dance"):
        assert len(leads) == 2 and "[VFX] DONE" in log and "[STAGEFX] PASS " in log
        if case == "kabuki":
            assert "[VFX] PASS grounded on deck" in log
    elif mid == "M140":
        assert len(leads) == 4 and leads[1]["model"] > leads[0]["model"] + .10
        assert all(abs(p["model"] - p["ray"]) < .001 for p in [leads[0], *leads[2:]])
        assert abs(leads[-1]["x"] - leads[0]["x"]) + abs(leads[-1]["z"] - leads[0]["z"]) > .08
    else:
        if mid == "M511":
            assert len(events) >= 5
        assert all(abs(p["model"] - p["ray"]) < .001 for p in [*leads, *events])
    print(name, len(leads), "leader samples,", len(events), "events", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--engine"]:
        import onlyone
        for case in sys.argv[2:] or CASES:
            with onlyone.lock("engine", 300):
                exercise(case)
    else:
        unittest.main()
