# Level 20 Dragon control: Gendo and Yosai at the cove

**Both builds won twice in 2–3 rounds with 62.62–67.12% party HP left.** All four fights met the target. This is a level 20 calibration on M318 group 1, not a test at its story level of 21. No change to the Kappa is warranted from this sample. E430 also appears on M319 and M492.

| Build | Run | Rounds | Party HP left | Damage to Kappa by round | Gendo opening | Yosai opening |
|---|---:|---:|---|---|---:|---:|
| typical | 1 | 3 | 627/955 (65.65%) | 911 / 994 / 477 | 296 | 615 |
| typical | 2 | 2 | 641/955 (67.12%) | 703 / 1679 | 276 | 427 |
| min | 1 | 3 | 598/955 (62.62%) | 850 / 1525 / 7 | 245 | 605 |
| min | 2 | 3 | 613/955 (64.19%) | 657 / 943 / 782 | 256 | 401 |

## What the party totals hide

- **Yosai dealt 7,993 of 9,528 effective damage (84%).** He opened with Tiger Tattoo before the first stat dump every time. His 191 PATK is a combat snapshot. In typical run 2 his round-two Dragon's Breath triggered a Void crit. The hits logged 1,287 and 1,247, but the two Kappa had only 764 and 915 HP left. That ended the fight before Gendo could act again.
- **Gendo attacked in both builds.** Typical Gendo equipped W110 and opened with Katana Strike at 184 PATK. Minimum Gendo used Bo Strike at 123 PATK. Gear and job overrides differ, so this does not isolate the weapon effect. In typical run 1 his Void crit hit for 858 against just 146 HP. In minimum run 1 his second Bo Strike left 7 HP; Yosai finished the fight before Gendo's selected Interrogate executed.
- **The harness overstated final HP.** Each executed Dragon's Breath cost Yosai 51 HP. Replaying those costs and his 35 HP regeneration in order put him 16 HP below the harness in three fights and 51 below it in typical run 2. The table uses replayed HP. All 14 incoming hit snapshots matched, including one miss.

## [Actor measurements](calibration-lv20-dragon.csv) and setup

These four visible normal-speed runs used the v178 comparison build at `a1c494db6`. Each recorded victory music, no surprise round and two Kappa. Both enemies printed `LV1` but matched all six stats of level 21 E430, including 1,191 HP each. Both travelers printed level 20. Damage is capped separately at each target's remaining HP. `foe_dpr` divides effective damage by battle rounds, including rounds where an ally finished first.

Use `tools/balance_encounters.py M318 --groups M318:1 --yosai both --build typical --list` and repeat with `--build min --no-jobs` to inspect the story setups. Yosai is mandatory. The gear and job specifications match at levels 20 and 21. For this control, change only `-debuglv` to `20` in the engine launch, retain `-rtauto` and use no story flags. Run each twice and preserve the logs separately.

Typical added W110 for Gendo, A102 and A109 for both travelers, and rank 6 J012/J018. Minimum used `lead P102;party P132` without overrides. Yosai still started as Monk level 6; Gendo's minimum J012 unlock appeared after combat.
