# Level 5 Dragon ruins: Gendo and Yosai against two Hungry Ronin

**Keep E429 unchanged.** Gendo and Yosai won all eight fights in 2–4 rounds. All four story-minimum runs and both typical M311 runs met the target. Both typical M312 runs finished above 90% party HP, but the same foes and party builds appeared on both maps. The difference in those four typical fights was who took the hits.

| Map | Build | Run | Rounds | Party HP left | Effective damage to ronin by round | Result |
|---|---|---:|---:|---:|---|---|
| M311 g2 | Typical | 1 | 2 | 293/331 (88.52%) | 224 / 256 | Target |
| M311 g2 | Minimum | 1 | 2 | 291/331 (87.92%) | 189 / 291 | Target |
| M311 g2 | Typical | 2 | 2 | 293/331 (88.52%) | 220 / 260 | Target |
| M311 g2 | Minimum | 2 | 3 | 287/331 (86.71%) | 175 / 219 / 86 | Target |
| M312 g1 | Typical | 1 | 2 | 312/331 (94.26%) | 213 / 267 | Easy |
| M312 g1 | Minimum | 1 | 3 | 287/331 (86.71%) | 172 / 205 / 103 | Target |
| M312 g1 | Typical | 2 | 2 | 312/331 (94.26%) | 208 / 272 | Easy |
| M312 g1 | Minimum | 2 | 4 | 271/331 (81.87%) | 183 / 223 / 48 / 26 | Target |

## What drove the results

- **Target selection:** In both typical M311 fights Gendo took 19 damage. In both typical M312 fights the ronin attacked only Yosai. Yosai regenerated all the damage he took in each typical fight, then spent 19 HP on Dragon's Breath. The harness missed those events and reported 92.75% and 92.15% on M311, enough to misclassify both wins as easy. The table uses chronological HP changes, not the last damage snapshot.
- **Gendo's weapon:** All four typical logs confirm W100 (Ronin's Katana) in slot 0. Gendo had 72 PATK and opened with Katana Strike for 112–122 damage. At minimum he had 53 PATK and opened with Bo Strike for 66–75. The builds also differ in armor and jobs, so this is not an isolated weapon test.
- **Yosai's stance:** His first stat line showed 52 PATK in the three fights where it preceded Fire Fist and 60 in the five where it followed the hit. Both builds showed both values. Fire Fist applies a PATK stance (K113); don't treat the higher snapshot as a permanent build bonus.
- **Healing:** In M312 minimum run 2, Gendo dropped to 64/132 HP. Yosai healed him for 66 with Arrowroot and paid 29 HP in addition to the earlier 19 for Dragon's Breath. Gendo survived another hit and finished at 110 HP. Yosai regenerated 13 twice and finished at 161 HP.

## [Actor measurements](calibration-lv05-dragon.csv)

These were visible, normal-speed fights on the v178 comparison build (`1dfdb94b`), not a test of the current release. All logs recorded victory music, no defeat and no surprise round. The target is a win in 2–5 rounds with 50–90% HP left. Easy means above 90% before rounding. Yosai was mandatory. Both travelers were level 5. Exactly two ronin spawned each time, not three. Both printed `LV1` but matched all six combat stats of level 5 E429, including 240 HP each. The same enemy also appears on M309 and M310 and in mixed groups on M311 and M312.

`r1`–`r4` cap damage at remaining HP per foe. `foe_dpr` divides by battle rounds, not personal actions. `foe_raw` includes overkill and hits at zero HP. In M311 minimum run 2, Dragon's Breath logged 78 and 76 against the same 240 HP snapshot on the sole surviving ronin. Its next snapshot was 86 HP. In M312 typical run 2, the final 203 hit at zero HP contributed nothing. `first_stat_after_fire_fist` records the timing of the shared stat dump; `void_crit` counts the named actor's critical markers. Healing is separate from incoming damage and regeneration.

To reproduce, run `tools/balance_encounters.py M311 M312 --groups M311:2,M312:1 --yosai both --build typical`, then replace `--build typical` with `--build min --no-jobs`. Repeat each once, preserving the logs. No story flags were needed. Both builds used P102 and P132; typical added W100 for Gendo, A102 for both and rank 2 jobs J012/J018.
