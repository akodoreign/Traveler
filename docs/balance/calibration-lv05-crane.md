# Level 5 Crane road: M203, grey wolves (group 1)

**Leave the wolves unchanged for now.** Solo Rensei won in three rounds on both builds. At story minimum he finished at 53.8% HP, close to the lower end of the 50–90% target. Only the typical party with Yosai finished above 90%, even after accounting for Dragon's Breath. A blanket increase to E312 would also affect M204.

These are six visible, normal-speed fights on version 178 (`1dfdb94b`), not the current release. Each log recorded victory music, no defeat and no surprise round. The target is a win in 2–5 rounds with 50–90% of party HP. “Easy” here means above 90% after HP adjustments, not the harness's older threshold.

| Build | Run | Yosai | Rounds | Party HP left | Direct damage to wolves by round | Result |
|---|---:|---|---:|---:|---|---|
| Typical | 1 | No | 3 | 90/132 (68.2%) | 113 / 136 / 23 | Target |
| Minimum | 1 | No | 3 | 71/132 (53.8%) | 104 / 136 / 32 | Target |
| Typical | 1 | Yes | 2 | 312/331 (94.3%) | 218 / 190 | Easy |
| Minimum | 1 | Yes | 2 | 265/331 (80.1%) | 197 / 211 | Target |
| Typical | 2 | Yes | 2 | 301/331 (90.9%) | 136 / 272 | Easy |
| Minimum | 2 | Yes | 2 | 289/331 (87.3%) | 229 / 179 | Target |

## What the fights show

- **Solo:** Both runs included a round-two Void critical against the undamaged wolf. Rensei took 42 direct damage on typical and 61 on minimum. The wolves used different attacks, so this pair alone cannot isolate the effect of equipment.
- **With Yosai:** The engine spawned three wolves instead of two. In the first typical fight all three attacked Yosai for a combined 1 HP. On the repeat, Pack Bite took 11 HP from Rensei. The minimum party took more damage in both runs. In minimum run 1, Dragon's Breath finished all three wolves before Rensei's planned second strike landed.
- **HP accounting:** The harness reported 99.7% and 96.1% for the two typical pairs. Yosai regenerated 1 and 2 HP respectively, then paid 19 HP for Dragon's Breath each time. The minimum runs restored 10 and 13 HP before the same cost. The table uses the resulting HP, not the last incoming hit alone.

## [Actor measurements](calibration-lv05-crane.csv)

`r1`–`r4` count direct damage up to each wolf's remaining HP. Blank cells follow victory. `foe_dpr` divides by battle rounds; `foe_raw` includes excess damage. In typical run 2, only one wolf remained when Dragon's Breath logged hits of 237 and 221 against the same 136 HP. It contributed 136, not 272. The other repeated snapshots were 37 HP in typical run 1 and 22 in minimum run 2. Capped party damage reconciles to 272 solo and 408 with Yosai.

E312 is listed at level 5 in the data. The battle stat lines print `LV1` for the wolves but match the data's 136 HP, 24 PATK, 41 PDEF, 10 MATK, 37 MDEF and 20 AGI. The level in the table title and the CSV refers to the travelers, verified at level 5.

To reproduce the parties, run `tools/balance_encounters.py M203 --groups M203:1 --yosai both --build typical` and then replace `--build typical` with `--build min --no-jobs`. Repeat each with `--yosai with`, preserving logs between runs. All launches used `G232=6`, lead P101 and optional P132.
