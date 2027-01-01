# Level 20: two Yurei encounters on the Crane and Phoenix roads

**Keep both groups unchanged. Recheck solo Rensei before making E320 harder.** All 16 fights ended in victory, but both minimum solo runs ended below a quarter of Rensei's HP. The two typical solo runs were on target. These are small samples from the v178 comparison build, not tests of the current release.

## Why Rensei needed six rounds

On M216, minimum Rensei lost 263 and 260 HP to five hits apiece. Terror stopped him in round 5 of the first fight and rounds 4 and 5 of the second. Those were his only zero-damage rounds. The Yurei landed 59 and 118 damage respectively during those rounds. The log shows a selected kata even when the attack is canceled: `RokuganHazard.sk` replaces a non-idle skill with S000 when the K007 Terror roll succeeds. Grief Wail (S136) can apply K007. These were not autoplay stalls.

Typical Rensei never froze solo, took 62 and 127 damage, and dealt 356.33 and 267.25 effective damage per battle round versus 178.17 in each minimum run. The kits also differed in gear and job overrides. Two runs each cannot isolate the effect of gear from the timing of Terror and critical hits. Repeat the comparison with and without freezes before tuning.

On M283, Haruki opened all eight fights with Self No Self. His zero opening damage reflects setup, not Terror. In the five-round typical fight, Ashimita froze in round 2 and Haruki in round 3. In all four minimum fights Ashimita's first incoming snapshot showed 426/489 HP. The [actor CSV](calibration-lv20-yurei.csv) keeps that 63 HP gap separate from enemy damage.

## Recorded wins

M216 group 5 has Rensei versus E320 (level 23, 1,069 HP). M283 group 3 has Haruki and Ashimita versus E404 (level 22, 2,426 HP), also used on M284 group 3. Each fight with Yosai spawned **two** of the indicated Yurei, rather than one. The enemy stat lines printed `LV1`, but all six stats matched the respective enemy data.

| Map | Build | Yosai | Run | Rounds | Party HP left | Enemy HP removed by round | Result |
|---|---|---|---:|---:|---|---|---|
| M216 | typical | without | 1 | 3 | 276/338 (81.66%) | 185 / 172 / 712 | target |
| M216 | typical | without | 2 | 4 | 211/338 (62.43%) | 245 / 190 / 596 / 38 | target |
| M216 | min | without | 1 | 6 | 75/338 (22.19%) | 130 / 118 / 381 / 146 / 0 / 294 | hard |
| M216 | min | without | 2 | 6 | 78/338 (23.08%) | 147 / 142 / 631 / 0 / 0 / 149 | hard |
| M216 | typical | with | 1 | 2 | 798/849 (93.99%) | 758 / 1380 | easy |
| M216 | typical | with | 2 | 4 | 735/849 (86.57%) | 663 / 529 / 672 / 274 | target |
| M216 | min | with | 1 | 3 | 698/849 (82.21%) | 636 / 935 / 567 | target |
| M216 | min | with | 2 | 3 | 780/849 (91.87%) | 593 / 649 / 896 | easy |
| M283 | typical | without | 1 | 3 | 847/933 (90.78%) | 194 / 1369 / 863 | easy |
| M283 | typical | without | 2 | 5 | 780/933 (83.60%) | 133 / 1340 / 541 / 367 / 45 | target |
| M283 | min | without | 1 | 3 | 682/933 (73.10%) | 221 / 414 / 1791 | target |
| M283 | min | without | 2 | 3 | 691/933 (74.06%) | 135 / 364 / 1927 | target |
| M283 | typical | with | 1 | 4 | 1142/1444 (79.09%) | 574 / 3060 / 722 / 496 | target |
| M283 | typical | with | 2 | 3 | 1268/1444 (87.81%) | 564 / 2444 / 1844 | target |
| M283 | min | with | 1 | 4 | 1119/1444 (77.49%) | 618 / 1125 / 2447 / 662 | target |
| M283 | min | with | 2 | 4 | 1161/1444 (80.40%) | 615 / 504 / 2723 / 1010 | target |

**11 target, 3 easy, 2 hard.** Use unrounded party HP. Above 90% counts as easy even after two rounds; below 45% or over six rounds counts as hard. Target is 50–90% in 2–5 rounds. The old classifier missed the two three-round easy results.

## Evidence and reproduction

Audited Frank's December 31 normal-speed visible launches at `c28a600b1` against both harness plans. Each had a window record, `-rtauto`, victory music and no surprise round. The 32 actor rows use first combat snapshots, not base stats. Count rounds at `order now`, cap each burst against the remaining HP of its target and track duplicate foes separately. All 41,940 enemy HP reconciled across 60 rounds. Replaying healing, regeneration and selfburn in order matched 63 post-hit snapshots. `harness_hp_left` preserves the original reading; `hp_left` is the replay estimate. `terror_rounds` lists explicit freeze markers, not inferred misses.

Run `tools/balance_encounters.py M216 M283 --groups M216:5,M283:3 --yosai both --build typical` and repeat with `--build min --no-jobs` instead of `--build typical`. No flag overrides. Save logs per build and repeat each launch once. Minimum omits job overrides, but the game still reports Yojimbo level 6 for Ashimita and Monk level 6 for Yosai when present.
