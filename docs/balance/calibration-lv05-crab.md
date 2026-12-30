# Level 5 Crab road: M130, cave group 1

**Keep the beetle and viper unchanged for now.** Natsuko won all six fights, including both story-minimum solo runs. Her first solo pair ended at opposite ends of the HP range despite identical damage to enemies each round. Only the typical build got a surprise round. On the repeat neither build got surprise, and both ended at 138/221 HP in four rounds.

These are visible, normal-speed battles on version 178 (`1dfdb94b`), not tests of the current release. The target is a win in 2–5 rounds with 50–90% party HP remaining. The 47.1% win missed that range but stayed above the 45% hard cutoff.

| Build | Run | Yosai | Surprise | Rounds | Party HP left | Direct damage to foes by round | Result |
|---|---:|---|---|---:|---:|---|---|
| Typical | 1 | No | Yes | 3 | 205/221 (92.8%) | 119 · 168 · 9 | Easy |
| Minimum | 1 | No | No | 3 | 104/221 (47.1%) | 119 · 168 · 9 | Below HP target |
| Typical | 2 | No | No | 4 | 138/221 (62.4%) | 126 · 67 · 101 · 2 | Target |
| Minimum | 2 | No | No | 4 | 138/221 (62.4%) | 112 · 161 · 16 · 7 | Target |
| Typical | 1 | Yes | No | 2 | 357/420 (85.0%) | 232 · 192 | Target |
| Minimum | 1 | Yes | No | 3 | 359/420 (85.5%) | 243 · 175 · 6 | Target |

## What changed between fights

- **Solo:** Surprise canceled the enemies' opening actions in the first typical fight (`RokuganJobs.sk`, `onPreCommand`). Natsuko took only 16 damage. In the first minimum fight she took 95 direct damage and lost another 22 HP between snapshots. The small sample doesn't isolate a gear effect.
- **After Venom Fang:** Natsuko's HP fell from 147 to 125 in minimum run 1 and from 181 to 159 in typical run 2 between the round 2 hit and the next incoming hit. Both drops fit the 10% post-turn Poison effect available to Venom Fang (S182, K001). Neither log explicitly confirms the cause. The CSV records each difference as `hp_gap`, not direct damage. No unobserved final tick is assumed.
- **With Yosai:** The engine added a second Mamushi Viper (128 HP) alongside the original viper and Cave Beetle (168 HP). Yosai killed one viper with Fire Fist in each opening round. In the minimum fight Natsuko finished the beetle with a 282-point Void critical against just 6 HP. Counting the full hit would overstate her contribution.

## [Actor measurements](calibration-lv05-crab.csv)

The first order and stat lines confirm the spawned enemies. `r1`–`r4` cap direct hits at remaining HP and sum across actors to 296 solo or 424 with Yosai. Blank cells follow victory. `foe_dpr` uses battle rounds, not personal actions. `foe_raw` includes overkill. `incoming_direct` excludes status changes.

`hp_left` follows HP snapshots, regeneration and self-damage in log order. The harness alone reported 142 HP for Yosai in typical and 146 in minimum. In typical he then regenerated 13 and spent 19 on Dragon's Breath, leaving 136. In minimum the 146 already reflected the cost, then he regenerated 13 to finish at 159.

To reproduce the contexts, use `tools/balance_encounters.py M130 --groups M130:1 --yosai both --build typical`, then replace `--build typical` with `--build min --no-jobs`. Repeat each solo context with `--yosai without`. Save each log separately. All six logs contained `rt_victory.ogg` and none contained `DEFEATED`.
