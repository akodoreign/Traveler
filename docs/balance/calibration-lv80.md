# Level 80 calibration: M465, group 9 — Drowned Kansen

The eight travelers won all four normal-speed fights on version 178 (`1dfdb94b`). **Lure was followed by friendly fire in every fight and an ally knockout in three.** Gendo fell in round 2 on both first attempts but survived both repeats. Party HP alone hides this risk. These four observations do not establish a knockout rate or justify changing Gendo's stats.

## First pair

| Build | Result | Party HP left | Direct damage to foes by round | Mean per round |
|---|---|---:|---|---:|
| Typical, jobs and traits | Won in 4 | 7,299 / 9,095 (80.3%) | 14,726 · 31,101 · 73,946 · 5,705 | 31,369.5 |
| Story minimum, no job overrides | Won in 4 | 6,920 / 9,095 (76.1%) | 15,774 · 49,239 · 38,233 · 18,931 | 30,544.25 |

In both runs a Kansen used Lure (S180, Confuse) on the traveler who then struck Gendo. With typical equipment, Sayo's Katana Strike hit for 976 against 921 HP. With minimum equipment, Curse of the Cold left Gendo at 497 HP before Tamotsu's Yumi Strike hit for 754. Gendo had already used Breaking Waves with W151 in the typical run and Bo Strike with W144 in the minimum run. His low average does not indicate an autoplay stall.

## Matched repeats

Each build used the same battle arguments as its first run. Only the path to the executable changed. Both repeats met the round and HP targets.

| Build | Result | Party HP left | Direct damage to foes by round | Mean per round |
|---|---|---:|---|---:|
| Typical, jobs and traits | Won in 3 | 6,357 / 9,095 (69.9%) | 15,518 · 37,959 · 78,603 | 44,026.67 |
| Story minimum, no job overrides | Won in 4 | 8,009 / 9,095 (88.1%) | 12,045 · 8,762 · 62,790 · 48,483 | 33,020 |

- **Typical:** Lure hit Sayo twice in round 1. In round 3 her Katana Strike hit Rensei for 1,072 against his full 921 HP. Gendo finished with 705 HP.
- **Minimum:** Lure hit Sayo and Gendo. They dealt 2,148 damage to allies without a knockout. Shizue dropped to 169 HP before Tamotsu used Share the Stores. All eight survived.

## Reading the measurements: [first pair](calibration-lv80.csv) and [repeats](calibration-lv80-repeat.csv)

- `hp` through `agi` are in-battle `[RT] stat` snapshots, not unbuffed character-sheet values. `hp_left` uses `testbattle.party_hp`. Level 80 is the **party** level. E963 is level 80 in enemy data; the engine's enemy stat lines display LV1, with the expected 33,020 HP each.
- `r1`–`r4` count positive, non-missed direct hits to Drowned Kansen between `[RT] order now` markers, capped at remaining HP. `foe_dpr` divides by elapsed battle rounds, not personal actions. Zero means no damage to foes that round; blank means the fight had ended. `foe_raw` includes overkill. `ally_damage_capped` tracks friendly damage separately.
- The four foes started with 132,080 HP combined. In the first pair, capped direct hits account for 125,478 (typical) and 122,177 (minimum). The remaining 6,602 and 9,903 HP are not attributed to individuals. Both repeats reconcile to 132,080 each.

### Why a per-line cap can overcount

`RokuganBattle.sk` logs HP at recoil. `BattleSystem.sk` applies damage later in `hitAction`, so several hits can show the same pre-hit HP. Replay each foe's remaining HP separately. Equal HP alone does not identify a target: four fresh Kansen can all show 33,020.

In the minimum repeat, only two foes remained when Mitsue used Metsubishi in round 4. One had 4,643 HP and took hits of 4,593 and 4,918, both logged at 4,643. The other had 9,849 HP, took 3,017, then showed 6,832 for hits of 3,088, 4,559 and 4,794. Together they could lose only 14,492 HP. Capping each line independently would overstate Mitsue's damage by 10,202.

## Repeat the comparison

Run from the repository root in the project venv, with a visible desktop. Preserve `_art/preview/bal_M465_9.log` between commands because the harness reuses that name. The original observations used separate logs, the harness's `ec.plan`, `ec.spec`, `ec.jobs_spec` (typical only) and `ec.rtvar`, and the standard `engine_lock` and `testbattle.wait_end` launcher. Flags: `G1162=1,G1218=1,G1363=1`. No fast-forward.

```sh
python -E tools/balance_encounters.py M465 --groups M465:9 --yosai both --build typical
python -E tools/balance_encounters.py M465 --groups M465:9 --yosai both --build min --no-jobs
```
