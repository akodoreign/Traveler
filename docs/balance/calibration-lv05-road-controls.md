# Level 5 controls: Mitsue and Tamotsu on level 4 roads

**Keep both roads unchanged.** The parties won all eight fights in 2–3 rounds with 92.53–99.73% HP left. That clears the easy threshold (>90%) in every case, but the parties were one level above the story expectation. These are level 5 character measurements, not evidence that the level 4 encounters need stronger foes. Test at level 4 before tuning.

## Why these fights

Neither lead has a level 5 story row in the v178 comparison build (`1dfdb94b`). The earlier roads preserve the pre-recruit party and use exactly the same loadouts at levels 4 and 5. The later maps add both a companion and a typical job rank.

| Lead | Selected story context | Next story context | Hungry Ronin data |
|---|---|---|---|
| Mitsue (P105) | River road M350 g2, level 4, solo | M356, level 6, adds Yoritomo Rui (P136) | E453, level 4, 210 HP, 37 PDEF |
| Tamotsu (P106) | Valley road M390 g4, level 4, with Shinjo Ryuko (P140) | M397, level 7, adds Akodo Rin (P138) | E496, level 5, 408 HP, 41 PDEF |

Both groups start with one ronin. The extra foe log, first turn order and stat lines confirmed **two** in every fight with Yosai (P132). The enemies share a name, not a stat block. Each printed `LV1` but matched all six combat stats of its own data entry. Compare builds within a road and party, not damage across roads.

## Watched results

| Map | Build | Yosai | Ronin | Rounds | Party HP left | Direct damage by round | Unattributed foe HP loss |
|---|---|---|---:|---:|---|---|---:|
| M350 g2 | Typical | Without | 1 | 2 | 123/132 (93.18%) | 122 / 88 | 0 |
| M350 g2 | Minimum | Without | 1 | 2 | 128/132 (96.97%) | 67 / 122 | 21 |
| M350 g2 | Typical | With | 2 | 2 | 324/331 (97.89%) | 210 / 210 | 0 |
| M350 g2 | Minimum | With | 2 | 3 | 312/331 (94.26%) | 192 / 168 / 60 | 0 |
| M390 g4 | Typical | Without | 1 | 2 | 374/375 (99.73%) | 231 / 177 | 0 |
| M390 g4 | Minimum | Without | 1 | 2 | 347/375 (92.53%) | 249 / 159 | 0 |
| M390 g4 | Typical | With | 2 | 3 | 536/574 (93.38%) | 400 / 354 / 62 | 0 |
| M390 g4 | Minimum | With | 2 | 2 | 543/574 (94.60%) | 399 / 417 | 0 |

- **Mitsue:** Typical equipped W112 (Aiguchi) and showed 78 PATK versus 54 at minimum. With Yosai, her typical round-two Void critical logged 406 against 210 remaining HP. Only 210 counts. In the minimum solo fight, Poisoned Edge dealt 67 to a fresh ronin. The next snapshot showed 122 HP rather than 143. The 21 HP difference fits a 10% Poison tick (S140 has a 60% chance to apply K001), but the log did not record a tick. It is not part of her direct damage.
- **Tamotsu:** Both builds showed 62 PATK. Without Yosai, Tamotsu landed one Yumi Strike for 126 or 130 before Ryuko finished the fight on round two. The typical ronin struck Ryuko for 1; the minimum ronin struck Tamotsu for 28. Different targets limit what this pair says about armor.
- **Yosai:** In the minimum M390 fight, he took 21, regenerated 13 and spent 19 on Dragon's Breath. He finished at 172/199, not the harness's 178. The table uses chronological HP changes. His 60 PATK snapshot on typical M350 came after Fire Fist, unlike the other three snapshots at 52.

The [actor CSV](calibration-lv05-road-controls.csv) distinguishes `story_lv` from the observed `lv`. `r1`–`r4` cap each hit at that foe's remaining HP. `foe_dpr` divides by battle rounds, including rounds when an ally ended combat first. `foe_raw` includes overkill. `hp_gap` is for party members only. Across the fights, 3,687 direct damage and 21 unattributed HP account for all 3,708 enemy HP.

## Reproduction

Use `tools/balance_encounters.py M350 M390 --groups M350:2,M390:4 --kind story --yosai both --build typical --list`, then list again with `--build min --no-jobs` instead of `--build typical`. Each listed `-rt` string matches the one obtained by recomputing the build at level 5. Typical uses tier 1 gear and rank 2 jobs. Minimum uses neither shop overrides nor assigned jobs. No story flags are needed.

For each listed party, use `-testplay -battle MAP GROUP -debuglv 5 -rtauto -rt "PARTY_SPEC"` with the visible engine and normal speed. Do not change the map table: the ordinary harness runs these rows at **4**. Each combination ran once. All eight logs contain victory music and no surprise round or defeat.
