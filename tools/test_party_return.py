"""Check the roaming party after a scripted scene and on the mountain path."""
from pathlib import Path
from unittest.mock import patch
import sys
import test_party_feet as feet

CASES = ["scene", "path"]


def run(case, verify):
    name = "return_feet_" + case
    probe = "evalf " + str(feet.HERE.with_suffix(".sk"))
    if not verify:
        import playbot
        import test_torch_claims as claims
        if case == "scene":
            mid, pos, flags = "M287", "[22.0,2.40,8.15,0.0]", claims.BASE
            steps = ["wait 6700", "goto 50.3 16.5 7900", "goto 53.36 17.5 5900",
                     "until G1937 23000", "wait 2470", probe, "goto 41 17 10900",
                     "wait 2100", probe, f"shot {name}_out"]
        else:
            mid, pos, flags = "M431", "[24.25,2.00,10.50,0.0]", ""
            steps = ["wait 6200", probe]
            for i, x in enumerate([52, 53.6, 55.7, 57, 54.7, 52, 49]):
                steps += [f"goto {x} 21 8500", "wait 1410", probe, f"shot {name}_{i}"]
        with patch.object(playbot, "start_pos", return_value=pos):
            _, late = playbot._launch(name, mid, 44, 16.3, steps, lead="P104", party=claims.FULL,
                                      vars_=flags, lv="51", extra=["clock 8.3", "encinc 0"],
                                      hidden=True, fast=True, quiet=True, secs=195)
            assert not late
    log = (feet.OUT / name / "log.txt").read_text(errors="replace")
    assert "BOT finished" in log and not any(e in log for e in
        ["AN ERROR", "NOT reached", "NOT set", "BOT STUCK", " threw ", "Exception in thread"])
    rows = [list(map(float, line.split()[1:])) for line in log.splitlines() if line.startswith("[PARTY-SOLE]")]
    assert len(rows) == (8 if case == "scene" else 32), len(rows)
    treads = [list(map(float, line.split()[1:])) for line in log.splitlines() if line.startswith("[TREAD]")]
    if case == "path":
        assert len(treads) == 2*len(rows)
    for j, row in enumerate(rows):
        actor, x, z, y, offset, floor, left, right = row
        assert actor == j % 4 and floor > -770, row
        # Only at the stair edge may a foot rest on a different measured tread.
        if case == "path" and actor and abs(x - 27.) <= .081:
            near = treads[2*j:2*j+2]
            assert all(t[0] == actor and abs(abs(t[1]-x) - .08) < .001 for t in near)
            floor = min([floor, near[0][2], near[1][2]], key=lambda h: abs(h - min(left, right)))
        assert abs(y - offset - floor) < (.05 if case == "scene" else .13), row
        assert abs(min(left, right) - floor) < .19, row
    if case == "path":
        assert max(r[5] for r in rows) > rows[0][5] + .45
        assert abs(rows[0][5] - rows[-4][5]) < .05
    print(case, len(rows), "ground checks passed")


if __name__ == "__main__":
    assert sys.argv[1] in ["--engine", "--verify"]
    for case in sys.argv[2:] or CASES:
        run(case, sys.argv[1] == "--verify")
