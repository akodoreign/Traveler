"""Run --engine to check native field feet or --verify to recheck the saved logs."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve()
ROOT = HERE.parents[1]
FIELD = ROOT / "_tools/rpgcobo-tool/project/plugin/rokugan/RokuganField.sk"
OUT = ROOT / "_art/preview/bot"
CASES = {
    "summit": ("P104", "P102,P105,P131", [(36, 16), (26, 16), (42, 16)]),
    "pair": ("P100", "P101", [(34, 17), (23, 17), (42, 17)]),
}


class PartyFeet(unittest.TestCase):
    def test_target_space(self):
        source = FIELD.read_text(encoding="utf8").split("::Rokugan.partyFollow <-", 1)[1]
        loop = source.split("::RPGStage._rt_body_pf", 1)[0]
        self.assertIn('y - (pl["fieldSupport"] ?? 0.0) + (actor["fieldSupport"] ?? 0.0)', loop)
        self.assertIn("footY( o, pl.pos.y)", loop)
        self.assertIn("footY( o, tp.y)", loop)
        self.assertIn("o.pos( tp.x, y, tp.z)", loop)
        self.assertIn("o.pos.y + (y - o.pos.y) * s", loop)
        self.assertNotIn("tp.y =", loop)
        self.assertIn('!st["mainevent"]', loop)


def exercise(case, verify):
    name = "party_feet_" + case
    lead, team, stops = CASES[case]
    if not verify:
        import playbot
        probe = "evalf " + str(HERE.with_suffix(".sk"))
        steps = ["wait 6700", probe]
        for j, (x, z) in enumerate(stops):
            steps += [f"goto {x} {z} 13000", "wait 1770", probe, f"shot {name}_{j}"]
        _, late = playbot._launch(name, "M287", 44, 16.3, steps, lead=lead, party=team,
                                  lv="51", extra=["clock 8.3", "encinc 0"], quiet=True,
                                  hidden=True, fast=True, secs=145)
        assert not late
    log = (OUT / name / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not any(e in log for e in
        ["AN ERROR", "NOT reached", "BOT STUCK", " threw ", "Exception in thread"])
    rows = [line.split()[1:] for line in log.splitlines() if line.startswith("[PARTY-SOLE]")]
    group = len(team.split(",")) + 1
    assert len(rows) == group * (len(stops) + 1), rows
    for j, row in enumerate(rows):
        actor, x, z, y, offset, floor, left, right = map(float, row)
        assert actor == j % group and floor > -770, row
        assert abs(y - offset - floor) < .04, row
        assert -.045 < min(left, right) - floor < .16, row
    print(case, len(rows), "ground checks passed")


if __name__ == "__main__":
    if sys.argv[1:2] in (["--engine"], ["--verify"]):
        for case in sys.argv[2:] or CASES:
            exercise(case, sys.argv[1] == "--verify")
    else:
        unittest.main()
