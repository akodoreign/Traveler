# Shizue on the winter road: M254 group 4

**Solo Shizue can lose to Terror even at the intended level.** The minimum build won once and lost once at level 21. At level 20, all four typical runs met the target, but the solo minimum survived one fight with just 84 HP and lost the other. These are v178 comparison results, not a test of the latest release. Repeat the level 21 solo comparison in both builds before changing E369. Two attempts per condition cannot establish a loss rate.

## Story check: level 21, minimum solo

| Run | Rounds | Shizue HP left | Enemy HP removed by round | Terror stopped Shizue | Result |
|---:|---:|---|---|---|---|
| 1 | 3 | 331/486 (68.11%) | 243 / 0 / 1204 | 2 | target |
| 2 | 7 | 0/486 (0.00%) | 0 / 222 / 0 / 248 / 0 / 0 / 0 | 1, 3, 5, 6 | loss |

In the win, Shizue recovered from a freeze and landed a Void critical Spear Throw in round 3. It rolled 1,308 against 1,204 HP. In the loss, Terror canceled four turns, including the selected Spear Throw in round 6. The next Grief Wail took her last 41 HP before she could act. The Yurei still had 977 HP. These were interrupted actions, not an autoplay stall.

## Calibration: level 20, one below the story level

| Build | Yosai | Run | Foes | Rounds | Party HP left | Enemy HP removed by round | Result |
|---|---|---:|---:|---:|---|---|---|
| typical | without | 1 | 1 | 4 | 347/468 (74.15%) | 265 / 725 / 281 / 176 | target |
| typical | without | 2 | 1 | 2 | 405/468 (86.54%) | 295 / 1152 | target |
| min | without | 1 | 1 | 5 | 84/468 (17.95%) | 244 / 239 / 724 / 218 / 22 | hard |
| min | without | 2 | 1 | 6 | 0/468 (0.00%) | 198 / 226 / 635 / 0 / 0 / 0 | loss |
| typical | with | 1 | 2 | 3 | 852/979 (87.03%) | 718 / 997 / 1179 | target |
| typical | with | 2 | 2 | 3 | 846/979 (86.41%) | 740 / 977 / 1177 | target |
| min | with | 1 | 2 | 6 | 727/979 (74.26%) | 672 / 826 / 208 / 349 / 604 / 235 | outside |
| min | with | 2 | 2 | 3 | 599/979 (61.18%) | 692 / 778 / 1424 | target |

- Minimum solo won without a freeze. In the loss, Shizue froze in rounds 4 and 5. She selected a boosted Katana Strike in round 6, but the Yurei struck first and killed her with 388 enemy HP remaining.
- Adding Yosai also added a second Yurei. In the six-round minimum win, Yosai froze in round 3, then healed Shizue from 108 to 342 HP with Arrowroot in round 4. Six rounds misses the 2–5 round target but does not exceed the hard cutoff. The hard solo win was below 45% HP.

## Reproduction and checks

Use `tools/balance_encounters.py M254 --groups M254:4 --yosai both --build typical --list` and repeat with `--build min --no-jobs` in place of `--build typical`. The level 21 and level 20 party, gear and job specifications match within each variant. For the controls change only `-debuglv` to `20`; keep the story check at `21`. No flag overrides. Minimum keeps W100 with no job override; Yosai still starts as Monk level 6. Typical uses W110 and Tactician 6 for Shizue. Each launch on `219639295` used a visible normal-speed window with `-rtauto`, had a victory or defeat marker, and had no surprise round.

The [actor CSV](calibration-lv20-lion.csv) separates levels and records the first combat stat snapshot, not unmodified base stats. E369 printed `LV1` but its six stats matched level 22 enemy data, including 1,447 HP. Damage is capped per live target and divided by battle rounds, including freezes and knockouts. The 14 actor rows account for 18,893 enemy HP removed over 42 rounds. Replay healing, regen and selfburn chronologically for `hp_left`; `harness_hp_left` is the uncorrected reading. No unexplained party HP gaps remained.
