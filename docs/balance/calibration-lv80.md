# Level 80 calibration: M465, group 9 — Drowned Kansen

On version 178 (`1dfdb94b`), the eight travelers won both normal-speed runs, but **Gendo fell in round 2 both times**. Party HP alone hides the knockout. With just one fight per build, this is a reason to repeat the matchup, not to change stats.

| Build | Result | Party HP left | Direct damage to foes by round | Mean per round |
|---|---|---:|---|---:|
| Typical, jobs and traits | Won in 4 | 7,299 / 9,095 (80.3%) | 14,726 · 31,101 · 73,946 · 5,705 | 31,369.5 |
| Story minimum, no job overrides | Won in 4 | 6,920 / 9,095 (76.1%) | 15,774 · 49,239 · 38,233 · 18,931 | 30,544.25 |

In both runs a Kansen used Lure (S180, Confuse) on the traveler who then struck Gendo. With typical equipment, Sayo's Katana Strike hit for 976 against 921 HP. With minimum equipment, Curse of the Cold left Gendo at 497 HP before Tamotsu's Yumi Strike hit for 754. Gendo had already used Breaking Waves with W151 in the typical run and Bo Strike with W144 in the minimum run. His low average does not indicate an autoplay stall.

## Reading the [per-traveler measurements](calibration-lv80.csv)

- `hp` through `agi` are in-battle `[RT] stat` snapshots, not unbuffed character-sheet values. `hp_left` uses `testbattle.party_hp`. Level 80 is the **party** level. E963 is level 80 in enemy data; the engine's enemy stat lines display LV1, with the expected 33,020 HP each.
- `r1`–`r4` count direct damage by source to Drowned Kansen between `[RT] order now` markers. Sum positive non-misses, capping each at target HP **before** that hit. `foe_dpr` divides by all four rounds, including zeros for support, early victory or incapacitation. It is not damage per personal action. `foe_raw` includes overkill. `ally_damage_capped` tracks friendly damage separately.
- The four foes started with 132,080 HP combined. Capped direct hits account for 125,478 (typical) and 122,177 (minimum). The remaining 6,602 and 9,903 HP are not attributed to individuals. Do not treat direct-hit totals as a complete HP ledger.

## Repeat the comparison

Run from the repository root in the project venv, with a visible desktop. Preserve `_art/preview/bal_M465_9.log` between commands because the harness reuses that name. The original observations used separate logs, the harness's `ec.plan`, `ec.spec`, `ec.jobs_spec` (typical only) and `ec.rtvar`, and the standard `engine_lock` and `testbattle.wait_end` launcher. Flags: `G1162=1,G1218=1,G1363=1`. No fast-forward.

```sh
python -E tools/balance_encounters.py M465 --groups M465:9 --yosai both --build typical
python -E tools/balance_encounters.py M465 --groups M465:9 --yosai both --build min --no-jobs
```
