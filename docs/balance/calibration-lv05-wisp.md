# Level 5 calibration: one wisp group on two roads

On version 178 (`1dfdb94b`), Shizue's party met the round and HP targets on the Lion road in all four fights. Haruki and Ashimita cleared the Phoenix group in one or two rounds with at least 93.2% HP left. **Check the Phoenix group before changing the shared enemy.** Each configuration was played once, not enough to estimate win rates or rank the builds.

Both groups start with one level 6 Will-o'-wisp (E356, 320 HP). With Yosai, `RokuganBattle.sk` → `extraFoes` added a second wisp on each road. The initial order, enemy stats and `2 foes instead of 1` lines confirm this. Compare roads within the same Yosai column; hiring him also changes the opposition.

| Road and group | Build | Yosai | Wisps | Win in rounds | Party HP left | Direct damage to foes by round |
|---|---|---|---:|---:|---:|---|
| Lion M250 g4 | Typical | No | 1 | 4 | 121/155 (78.1%) | 103 · 105 · 98 · 14 |
| Lion M250 g4 | Minimum | No | 1 | 3 | 90/155 (58.1%) | 103 · 98 · 119 |
| Lion M250 g4 | Typical | Yes | 2 | 4 | 313/354 (88.4%) | 152 · 257 · 122 · 109 |
| Lion M250 g4 | Minimum | Yes | 2 | 2 | 296/354 (83.6%) | 149 · 491 |
| Phoenix M278 g2 | Typical | No | 1 | 1 | 298/298 (100%) | 320 |
| Phoenix M278 g2 | Minimum | No | 1 | 1 | 298/298 (100%) | 320 |
| Phoenix M278 g2 | Typical | Yes | 2 | 2 | 491/497 (98.8%) | 505 · 135 |
| Phoenix M278 g2 | Minimum | Yes | 2 | 2 | 463/497 (93.2%) | 320 · 320 |

Haruki opened with a two-point Void boost (×3) on Bo Strike in all four Phoenix runs. Each hit exploited the wisp's weakness and opened Suki. Without Yosai, the raw hits were 444 and 540 against 320 HP; neither Ashimita nor the wisp got to attack. This measures the opening burst, not sustained damage. A useful control is M278 g1, which starts with two wisps. E356 also appears in M250 g4, M251 g4 and M279 g1. No stats or groups changed.

## Reading the [individual results](calibration-lv05-wisp.csv)

- `hp` through `agi` are the engine's in-battle stat snapshots. Stances can already be active. `r1`–`r4` count direct damage between `[RT] order now` markers. A zero means no damage that round; a blank means the battle ended. `foe_dpr` divides by battle rounds, not actions. `foe_raw` includes overkill.
- Each hit matched a living wisp's pre-hit HP. Replaying separate HP balances accounts for exactly 320 or 640 HP in every fight. All eight logs contain `rt_victory.ogg` and none contains `DEFEATED`.
- `hp_left` replays hits, regeneration and self-damage in order, checking subsequent HP snapshots. `harness_hp_left` is `testbattle.party_hp`, which misses changes after the last damage line. In the typical Lion fight with Yosai, his last incoming strike left 186 HP. He regenerated 13 and paid 19 for Dragon's Breath, finishing at 180. The corrected party total puts this run inside the 50–90% target. `regen` and `selfburn` are whole-fight magnitudes, not adjustments to add to the harness result.

## Repeat the sample

Use a visible desktop at normal speed. Select the Lion context `M250` (P103), not `M250:phx`. The Phoenix context `M278` uses P104 with P131 and `G585=1,G588=1`. The sample used the harness's party and job specifications, `engine_lock` and `testbattle.wait_end` with separate logs for every run. Archive `_art/preview/bal_*.log` between the following commands because the CLI reuses filenames.

```sh
python -E tools/balance_encounters.py M250 M278 --groups M250:4,M278:2 --yosai both --build typical
python -E tools/balance_encounters.py M250 M278 --groups M250:4,M278:2 --yosai both --build min --no-jobs
```
