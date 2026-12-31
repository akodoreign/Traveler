# Level 20: Sayo on the river road (M422, group 2)

**Keep this encounter unchanged.** All eight fights met the target of a win in 2–5 rounds with 50–90% party HP left. Sayo took two rounds alone and three with Yosai. The extra round came against twice as much enemy HP: the engine added a second Paddy Python when Yosai joined. These results are for the v178 comparison build, not the current release.

| Build | Yosai | Run | Pythons | Rounds | Party HP left | Damage to foes by round | Result |
|---|---|---:|---:|---:|---|---|---|
| Typical | Without | 1 | 1 | 2 | 390/444 (87.84%) | 785 / 591 | Target |
| Typical | Without | 2 | 1 | 2 | 331/444 (74.55%) | 621 / 755 | Target |
| Minimum | Without | 1 | 1 | 2 | 372/444 (83.78%) | 742 / 634 | Target |
| Minimum | Without | 2 | 1 | 2 | 369/444 (83.11%) | 705 / 671 | Target |
| Typical | With | 1 | 2 | 3 | 786/955 (82.30%) | 1163 / 1118 / 471 | Target |
| Typical | With | 2 | 2 | 3 | 717/955 (75.08%) | 1226 / 1088 / 438 | Target |
| Minimum | With | 1 | 2 | 3 | 681/955 (71.31%) | 900 / 893 / 959 | Target |
| Minimum | With | 2 | 2 | 3 | 732/955 (76.65%) | 1082 / 1173 / 497 | Target |

## What the averages hide

- **Solo:** Both builds averaged 688 effective damage per round because each cleared 1,376 HP in two rounds. Striking as Water opened for 785 and 621 in typical, 742 and 705 in minimum. Sayo finished each fight with a Void ×2 Katana Strike. Only the first minimum fight logged a Void critical. The python acted before Sayo in both rounds of the typical repeat, landing two hits instead of one.
- **With Yosai:** Tiger Tattoo opened every fight. Yosai finished each with Dragon's Breath before Sayo acted in round three. In minimum run 1 her second-round strike rolled 488 against a python with just 39 HP left. Her 173.67 effective damage per battle round there is not a measure of her potential damage per action.
- **HP costs:** Yosai spent 51 HP twice in each paired fight. In typical run 2 all three enemy hits went to Sayo. Yosai regenerated only 35, leaving him at 444/511 despite the harness reporting full health. The other three paired runs each logged 70 regeneration. All 18 party hit snapshots matched the replay.

## Measurement and reproduction

The [actor CSV](calibration-lv20-ronin.csv) records the first combat stats, not fixed base stats. Sayo showed 176 PATK and 71 AGI before Striking as Water (K102), versus 204 and 113 when the first snapshot followed it. Both readings occurred with the same typical solo loadout. Each python printed `LV1`, but its six stats matched level 20 E540. Each hit was capped at the remaining HP of its target; direct damage accounts for all 16,512 enemy HP. This is not the E462 python on M359. E540 also appears on M425 g2 and M428 g3.

On v178 (`1dfdb94b`), run `tools/balance_encounters.py M422 --groups M422:2 --yosai both --build typical` and repeat with `--build min --no-jobs` instead of `--build typical`. Preserve each log and repeat both pairs once. Use `G1039=1`, P107 and optional P132. Typical adds A109 and Herbalist 6 to Sayo, A102/A109 and Monk 6 to Yosai. Minimum sets no gear or job overrides; the game still reports Monk Lv 6 for Yosai before combat. All eight normal-speed, visible launches used `-rtauto` and logged victory music without a defeat or surprise round.
