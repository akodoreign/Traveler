# Level 5 Phoenix control: M278, West tower

**The larger group gave the wisps time to act, but only one of four wins fell inside the HP target.** In that fight Haruki hit Ashimita for 71 HP in round 3 after Lure. The wisps themselves dealt just 23 damage. Don't increase E356's stats across roads on this evidence: [Lion's first four runs](calibration-lv05-wisp.md) already met both targets.

This is a version 178 comparison (`1dfdb94b`), not a test of the current release. Each row represents one visible, normal-speed battle. M278 g1 starts with two 320 HP wisps; the game added a third with Yosai. The first turn order and enemy stat lines confirm the counts.

| Build | Yosai | Wisps | Rounds | Party HP left | Direct damage to foes by round | Result |
|---|---|---:|---:|---:|---|---|
| Typical | No | 2 | 4 | 204/298 (68.5%) | 259 · 244 · 76 · 61 | Target |
| Minimum | No | 2 | 3 | 270/298 (90.6%) | 252 · 220 · 168 | Easy |
| Typical | Yes | 3 | 2 | 454/497 (91.3%) | 330 · 630 | Easy |
| Minimum | Yes | 3 | 2 | 461/497 (92.8%) | 508 · 452 | Easy |

## Haruki's first Bo Strike

In both groups Haruki spent two Void points, struck a weakness and opened Suki in every fight. His opener killed its target in **one of four** g1 fights versus **four of four** in g2. The recorded boost alone didn't predict the damage:

- In three g1 fights, Lure hit Haruki before his turn. His raw strikes dealt 139, 133 and 147, short of the targets' remaining 200, 201 and 320 HP respectively.
- In the minimum g1 fight with Yosai, Lure hit Yosai instead. Haruki dealt 409 against 320 HP. On g2 no Lure hit Haruki before his opener, and three of the four openers were Void criticals. None of the g1 openers were Void criticals.

Turn order and criticals varied. These samples don't isolate a Lure effect or establish a kill probability. Before tuning the Phoenix group, repeat it and separate openings by whether Lure hit Haruki first and whether the strike was critical.

## [Actor results](calibration-lv05-west.csv) and checks

- The launch arguments matched the [g2 sample](calibration-lv05-wisp.md) except for the group number. Use `tools/balance_encounters.py M278 --groups M278:1 --yosai both --build typical`, then `--build min --no-jobs` instead of `--build typical`. Preserve each log before the harness reuses its name. All four contained `rt_victory.ogg` and no `DEFEATED`.
- Stats are in-battle snapshots. `r1`–`r4` are capped damage between turn-order markers, with blank cells after victory. `foe_dpr` divides by battle rounds, not personal turns. `foe_raw` includes overkill; `ally_damage_dealt` is separate.
- Separate wisp HP balances reconcile to 640 or 960 damage in every fight. In both Yosai runs the final two Dragon's Breath hits reported the same 320 HP on the last living wisp. The second hit could remove only 128 HP (typical) or 142 HP (minimum).
- `hp_left` includes regeneration and self-damage in log order. In the typical run Yosai paid 19 HP after his last snapshot; in minimum he regenerated 13 and paid 19. The uncorrected `harness_hp_left` party totals were 473 and 467, respectively. More than 90% HP left counts as easy.
