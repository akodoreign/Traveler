# Level 5 Ronin road: M419, carrion crows (group 1)

**Keep E529 unchanged for now.** Sayo won all eight fights. All four story-minimum runs met the target. Three typical runs finished above 90% HP, but one cleared that threshold by less than a tenth of a percentage point. The other typical solo run finished at 71.97% after an opening miss. Check M420 group 2 and M471 group 2 before considering a change to the shared crow.

These are visible, normal-speed fights on the version 178 comparison build (`1dfdb94b`), not the current release. Each log recorded victory music, no defeat and no surprise round. The target is a win in 2–5 rounds with 50–90% of total party HP left. The easy flag uses the unrounded fraction above 90%.

| Build | Run | Yosai | Rounds | Party HP left | Direct damage to crows by round | Result |
|---|---:|---|---:|---:|---|---|
| Typical | 1 | No | 2 | 124/132 (93.94%) | 133 / 133 | Easy |
| Minimum | 1 | No | 2 | 104/132 (78.79%) | 133 / 133 | Target |
| Typical | 2 | No | 3 | 95/132 (71.97%) | 0 / 133 / 133 | Target |
| Minimum | 2 | No | 2 | 102/132 (77.27%) | 133 / 133 | Target |
| Typical | 1 | Yes | 2 | 298/331 (90.03%) | 254 / 145 | Easy |
| Minimum | 1 | Yes | 2 | 261/331 (78.85%) | 246 / 153 | Target |
| Typical | 2 | Yes | 2 | 304/331 (91.84%) | 293 / 106 | Easy |
| Minimum | 2 | Yes | 2 | 282/331 (85.20%) | 290 / 109 | Target |

## What changed between runs

- **Solo:** Every landed attack killed a full-health crow. In typical run 1 only one crow hit Sayo. In typical run 2 both crows acted before her, she missed her first strike, and she took four hits in total. Striking as Water and a boosted Katana Strike finished the fight.
- **Peck Eyes:** Sayo missed her opening attack in three of the four fights where Peck Eyes hit her first, and in none of the other four. S179 has a 35% chance to apply Blind (K002), but the logs do not confirm application. The sample shows timing, not the cause of each miss.
- **With Yosai:** The engine added a third crow. Yosai opened both rounds with Dragon's Breath. In both first runs Sayo missed and Yosai dealt all 399 effective damage. In the repeats she finished one injured crow before the second cast. These short fights do not measure her sustained damage.
- **HP costs:** In each pair Yosai paid 19 HP, regenerated 13, then paid 19 again. In typical run 2 the crows dealt just 2 damage; the other 25 HP lost came from Yosai's net cost. His final HP was 172, not the harness's last damage snapshot of 178.

## [Actor measurements](calibration-lv05-ronin.csv)

The travelers were level 5. The crows printed `LV1` in combat but matched E529's level 3 data for HP, PATK, PDEF, MATK, MDEF and AGI. Each crow had 133 HP. The round columns cap hits at each target's remaining HP, totaling 266 solo or 399 with Yosai. `foe_dpr` divides by battle rounds, not personal actions; `foe_raw` includes overkill. `peck_before_first_action` counts landed Peck Eyes attacks on that actor before their first attack. `first_action_miss` records a miss on that opening attack.

To reproduce, run `tools/balance_encounters.py M419 --groups M419:1 --yosai both --build typical` and replace `--build typical` with `--build min --no-jobs` for the minimum. Repeat each once, preserving logs between runs. All launches used `G1039=1`, lead P107 and optional P132.
