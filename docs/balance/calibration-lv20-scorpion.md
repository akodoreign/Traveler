# Level 20: Mitsue against the Paddy Python (M359 g1)

**All eight fights ended in two rounds. Six left more than 90% party HP, including three of four typical runs.** The clearest sign of an easy fight was the typical pair with Yosai: the pythons did at most one point of damage in either run. Solo Mitsue was closer to the cutoff. Check M361 g1 before changing E462: that level 21 group already starts with two of the same python. No encounter changes in this sample.

## Watched results

Each build and party ran twice at the story level. The base group is one E462 (886 HP). With Yosai the engine added a second, confirmed by the spawn message, opening order and stat lines. All six foe stats matched the level 20 data despite `LV1` in the log. The table counts only actual HP removed, including selfburn and regeneration on the party side.

| Build | Yosai | Run | Pythons | Party HP left | Direct foe damage, rounds 1 / 2 | Result |
|---|---|---:|---:|---|---|---|
| Typical | Without | 1 | 1 | 303/338 (89.64%) | 671 / 215 | Target |
| Typical | Without | 2 | 1 | 312/338 (92.31%) | 666 / 220 | Easy |
| Minimum | Without | 1 | 1 | 308/338 (91.12%) | 429 / 457 | Easy |
| Minimum | Without | 2 | 1 | 307/338 (90.83%) | 414 / 472 | Easy |
| Typical | With | 1 | 2 | 798/849 (93.99%) | 1141 / 631 | Easy |
| Typical | With | 2 | 2 | 849/849 (100.00%) | 1038 / 734 | Easy |
| Minimum | With | 1 | 2 | 737/849 (86.81%) | 756 / 1016 | Target |
| Minimum | With | 2 | 2 | 798/849 (93.99%) | 843 / 929 | Easy |

## What changed between fights

- **Solo:** The fixed HP pool makes both builds look identical at 443 damage per round. The opening Shuriken Fan shows the difference: 666–671 with the typical kit (195 PATK), 414–429 at minimum (124 PATK). Typical Mitsue finished with Jade Tanto Strike; minimum used another Fan with a one-point boost. Only the second minimum solo log showed a Void critical.
- **With Yosai:** In the first minimum run, both pythons struck Mitsue for a combined 61. On the repeat she lost nothing. In three paired fights Yosai spent 51 HP on Dragon's Breath, finishing at 460/511. In the second typical fight the AI selected Breath but Mitsue killed the last python before Yosai acted. No selfburn occurred. His 191 PATK snapshot came after Tiger Tattoo, versus 156 before the stance in the other runs.
- **Hit accounting:** In the typical repeat, Shuriken Fan hit a python at 376 HP, hit it again at 155 and then switched to the fresh python at 886. In contrast, two Dragon's Breath bursts each repeated the final target's pre-hit HP (214 in typical run 1, 547 in minimum run 2). Count each remaining pool once. Direct damage accounts for all 10,632 foe HP, with no unexplained losses.

The [actor CSV](calibration-lv20-scorpion.csv) records first combat stats, damage per battle round, raw damage including overkill, and both the harness and reconstructed HP. All 11 party hit snapshots agree with the chronological replay. Classify easy using the unrounded fraction above 90%.

## Reproduction

On the v178 comparison build (`1dfdb94b`), list `tools/balance_encounters.py M359 --groups M359:1 --yosai both --build typical --list` and repeat with `--build min --no-jobs` in place of `--build typical`. No flags are required. Typical uses W137/A120 and Shinobi 6 on P105, plus A102/A120 and Monk 6 on optional P132. Minimum sets no equipment or job overrides.

Run each listed party twice with `-testplay -battle M359 1 -debuglv 20 -rtauto -rt "PARTY_SPEC"` in a visible, normal-speed window. All eight logs recorded victory music, no defeat and no surprise round.
