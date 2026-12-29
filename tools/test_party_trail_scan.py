"""Compare the party-follow target algorithm against the original prefix scan.

The reference uses the same left-to-right distance additions and threshold,
never interpolates, and falls back to the oldest point on a short trail.
This is a model-level regression test; tools/test_party_feet.py --engine
is still the native field regression gate.
"""
from math import dist
from pathlib import Path
import random
import unittest

FIELD = Path(__file__).resolve().parents[1] / "_tools/rpgcobo-tool/project/plugin/rokugan/RokuganField.sk"


def original(trail, leader, count, gap=1.1, escort=0.0):
    results, calls = [], 0
    for k in range(count):
        want, acc, prev = gap * (k + 1) + escort, 0.0, leader
        chosen = 0
        for i in range(len(trail) - 1, -1, -1):
            acc += dist(trail[i], prev)
            calls += 1
            prev = trail[i]
            if acc >= want:
                chosen = i
                break
        results.append(chosen)
    return results, calls


def single_pass(trail, leader, count, gap=1.1, escort=0.0):
    results, calls = [], 0
    i, acc, prev, point = len(trail) - 1, 0.0, leader, None
    for k in range(count):
        want = gap * (k + 1) + escort
        while i >= 0 and (point is None or not acc >= want):
            point = i
            i -= 1
            acc += dist(trail[point], prev)
            calls += 1
            prev = trail[point]
        results.append(point if point is not None and acc >= want else 0)
    return results, calls


class TrailScanTests(unittest.TestCase):
    def assert_equivalent(self, trail, leader, n, gap=1.1, escort=0.0):
        before, old_calls = original(trail, leader, n, gap, escort)
        after, new_calls = single_pass(trail, leader, n, gap, escort)
        self.assertEqual(before, after)
        self.assertLessEqual(new_calls, old_calls)
        self.assertLessEqual(new_calls, len(trail))

    def test_randomized_paths_and_escort(self):
        rng = random.Random(466)
        for _ in range(10000):
            trail = [(0., 0., 0.)]
            for _ in range(rng.randrange(0, 120)):
                # Turning paths, vertical movement, duplicate/settled points.
                prior = trail[-1]
                delta = (0., 0., 0.) if rng.randrange(5) == 0 else tuple(
                    rng.uniform(-.4, .4) for _ in range(3))
                trail.append(tuple(a + b for a, b in zip(prior, delta)))
            leader = tuple(x + rng.uniform(-.12, .12) for x in trail[-1])
            self.assert_equivalent(trail, leader, rng.randrange(8), escort=rng.choice((0., 3.3)))

    def test_exact_thresholds_short_trails_and_long_turns(self):
        self.assert_equivalent([(0., 0., float(i)) for i in range(12)], (0., 0., 11.), 7, gap=1.)
        self.assert_equivalent([(0., 0., 0.)], (0., 0., 0.), 7)
        self.assert_equivalent([(0., 0., 0.)] * 120, (0., 0., 0.), 7, escort=3.3)
        self.assert_equivalent([(0., 0., i * .13) for i in range(120)], (0., 0., 119 * .13), 7)

    def test_source_uses_one_monotonic_cursor(self):
        text = FIELD.read_text(encoding="utf-8-sig")
        loop = text.split("::Rokugan.partyFollow <-", 1)[1].split("::RPGStage._rt_body_pf", 1)[0]
        self.assertIn("local trailI = length( f.trail) - 1", loop)
        self.assertIn("trailAcc += trailPoint.hypot( trailPrev)", loop)
        self.assertIn("trailPoint && trailAcc >= want ? trailPoint : f.trail[0]", loop)
        self.assertNotIn("f.trail[i].hypot( prev)", loop)


if __name__ == "__main__":
    unittest.main()
