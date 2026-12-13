# Rokugan Traveler: RPG-Cobo → Unreal Engine 5.9 migration plan

The game on `main` (RPG-Cobo, version 175) stays the reference until the Unreal build matches it. This plan says what
gets ported, how, in what order, and how each piece is checked against the original.

## 1. What exists (measured 2026-12-13, version 175; line counts are `wc -l` of the `.sk` files)

| Part | Where on `main` | Size |
|---|---|---|
| Database | `_tools/rpgcobo-tool/project/data/*.json` | 20 files: 791 enemies, 642 skills, 356 items, 151 armours, 114 weapons, 51 jobs, 43 players, 146 conditions, 69 stores, 1,868 game variables, 12 macros, 96 spells, 43 world-map nodes (counts exclude each file's `_meta` entry) |
| Maps and events | `data/map.json` (37 MB) + `data/mapdata/*.bw` | 711 maps in `map.json`, 712 `.bw` files, 46,540 events |
| Event commands | inside events, skills, items, macros | 44 command types, 23,338 uses (11,719 are `cmd_showmsg`) |
| Embedded scripts | `cmd_script` commands | 1,553 Squirrel snippets, 96 distinct call shapes (`::Rokugan.pathBegin`, `arenaWon`, `fTrade`, …) |
| Game code (Traveler-specific) | `project/plugin/rokugan/*.sk` | 80 files, 28,933 lines of Squirrel |
| Base RPG code | `project/src/rpg/**/*.sk` | 43 files, 26,357 lines (events, battle, menus, objects) |
| Engine framework | `project/system/**`, `plugin/rpgtools/**`, `plugin/mapui/**`, the rest of `src/` | 130 files, 65,339 lines: renderer, UI toolkit, shaders and editor tools. **Not ported**; Unreal replaces them. |
| Map generator | `tools/gen_maps.py` | ≈23,000 lines of Python: designs each map as a cell grid (block id + height) plus objects |
| 2D art | `project/resource/{bust,enemy_pic,efx,icon,…}` | ≈4,100 PNG + 283 WebP |
| 3D art | packs (`rtpacks/`), sources in `_art/sources` | 4,920 `.mdl` + 462 `.mot` (RPG-Cobo formats); 721 `.glb` sources |
| Audio | `project/resource/{bgm,snd,voice_tts,IR}` | 94 WAV + 77 OGG |

## 2. Architecture decisions

1. **Data stays as the original JSON.** The database and `map.json` are copied unchanged into
   `RokuganTraveler/Content/GameData/` (packaged as non-asset files) and read by C++ at startup. There is no
   hand conversion to DataTables, so nothing can drift or be mistyped; re-syncing from `main` is a copy.
2. **Game state is a C++ subsystem** (`UTravelerStateSubsystem`): game variables (`G…`), party, inventory, money,
   conditions, flags. Saves use `USaveGame`.
3. **Events run in a C++ interpreter** (`UTravelerEventRunner`) that executes the original command blocks. Each of the
   44 commands is ported with its exact semantics from `src/rpg/setting/EventCommands.sk`. An unported command is
   a logged error that stops the event, never a silent skip.
4. **`cmd_script` runs on the real Squirrel VM**, embedded as a ThirdParty module (Squirrel 3.2, MIT licence). The
   globals the snippets use (`::rpgvar`, `::rpgstat`, `::Rokugan.*`) are bound to the C++ systems, so expression
   semantics (`!!`, `length`, table access) are exactly Squirrel's.
5. **Traveler systems are ported to C++** one file at a time from `plugin/rokugan/*.sk` (battle, AI, jobs, party,
   journal, markers, mini-games…), each with automation tests written from the original code's behaviour.
6. **Maps are rebuilt from data, not by hand.** The map cell grids and objects are exported (from `gen_maps.py`'s
   `MapSpec`, or by decoding `.bw`) and turned into Unreal geometry by an editor tool, one level per map.
7. **Nothing ships unverified.** Every phase ends with automation tests (`Automation RunTests Traveler`) run headless,
   plus a check against the RPG-Cobo original where one is possible.

## 3. Phases

| # | Phase | Done when |
|---|---|---|
| 0 | Project, toolchain, branch, exporter | Done (2026-12-13): `unreal-remake` branch; the project compiles and opens. |
| 1 | **Data and state**: load all 20 database files and `map.json`; game-variable store; party, inventory, money | Tests load every file and match record counts and spot values against the JSON. |
| 2 | **Event interpreter** without visuals: all 44 commands, then the Squirrel VM for `cmd_script` | A headless test runs every event's command tree in map.json with no "unsupported command" errors. Scripted fixtures check flags, items and money. |
| 3 | **Dialogue and menus**: message window with name, bust portrait and emotion; choices; main menu | Message and choice flows match the originals on sample scenes. |
| 4 | **Maps**: export cell grids and objects; generate levels; walking, collision, portals (`cmd_mapmove`) | Every map's portal resolves (the same static check the RPG-Cobo build has); the player can walk the first chapter. |
| 5 | **Battle**: turn order, shields and weaknesses (break), Void Points, jobs and traits, AI, enemy groups | Damage, break and turn-order tests reproduce numbers from the original formulas. |
| 6 | **Traveler systems**: journal and quest markers, paths, companions/guests/hirelings, shops, shrines, travel | Ported per file with tests. |
| 7 | **Mini-games**: archery, horse race, Memory, kabuki, miko dance, chase, castle games, arena | Each playable and scored like the original. |
| 8 | **Art and audio**: characters, foes, environments, HD-2D lighting, music and SFX | The look approved by the user. |
| 9 | **Parity run**: play every road start to finish against the original | No blocking differences. |

## 3a. Status

Run all tests with `powershell -File tools/run_tests.ps1` (build + headless automation; exit 0 only if every test
passes). Refresh game data first with `python -E tools/sync_gamedata.py <main checkout>`.

**Phase 1, in progress.**

- Done, with tests:
  - A JSON reader that keeps integers and floats apart (`FTravelerJson`).
  - The database, loading all 20 files. It's checked against Python's own parse of the same files: record counts,
    every value counted by kind, and the 46,540 events. A planted mismatch was confirmed to fail the test.
  - Port of `newGame()`: party slots, starting member, money and map.
  - Global variables (`G…`), with exact bool and int conversion on read and write.
  - System variables `MONEY` (including the original's "setting 0 is ignored" behaviour), `MAPID` and the stored
    system variables (`REMAPID`, `ENCOUNTER`, timers and so on).
  - The inventory (`RPGState` item functions): bags chosen by id (key items by `itemtype == 1`), stacking with the
    stacknum cap on merge only, separate objects for non-stacking copies, the `(n + 5) / 3 * 3` list sizing,
    reduce rules (costumes can't be removed; equipped copies don't count), swap, and money points (`N000`).
  - Players' status properties (jobs, equipment, lock bits, formation) from `player.json`, and the discover map
    (`discover`, `countup`, `discover1`, `discoverPlayer`). `NUM_I…` and `NUM_E…` read from them.
- Not yet: player stats (levels, experience, every score), ported with battle; `AVELV`/`MAXLV`; `RND99`; input
  (`BTN_*`); `G[i]`-style index access; the cross-save shared state (`::sharedstat`); saving and loading. Each
  unported variable reports `NotPorted` instead of guessing a value.
- Decisions and findings:
  - Item seeds come from Unreal's `FRandomStream`. The original seeds its generator from the clock, so exact
    random sequences were never reproducible anyway.
  - This engine ignores surplus call arguments (`discoverPlayer` calls the one-parameter `discover1` with two
    arguments on every new game). So writing a `NUM_…` variable is a silent no-op, not an error.
  - No record in version 175 has `MAXLV` above 1, so equipment upgrade levels are effectively unused.

**Phase 2, in progress.**

- How the original works: each command block is compiled to a Squirrel coroutine (`RPGEventCompiler`). Commands with
  a `parsecode` (`if`, `loop`, `iterate`, `choices`, `compute`, `ret`, `label`, `jump`, `comment`) are compiled
  inline; all others run through `execCommand`. Only those honour a command-level `reqs` condition and `_var`
  parameter substitution. The port walks the same blocks with an explicit frame stack (`FTravelerEventRunner`).
- Done, with tests:
  - Squirrel operator semantics (`FTravelerSquirrelOps`), checked against Squirrel 3.2's `sqvm.cpp`: integer
    division, `%g` float printing, cross-kind equality and ordering.
  - Variable scopes (work, then event, then game), `getvar`, `valcmp` and `reqchk` (`varcmp`, `ownitem`, `inparty`).
  - Flow: `if`/`else`, `loop` with its 4 ms sleep per pass, `choices`, `ret`, `label`/`jump` (outward), and macros
    with a work-variable copy, `mvarmap` event variables and `retvar`.
  - `compute`, `arrayop` (`new`/`add`/`set`/`len`), `wait`, `moneyop`, `itemop` and `memberop`, all with the
    original's `ERROR` codes, plus `mapmove` with `RETPORTAL`/`CURPORTAL`.
  - The 34 presentation and world commands go to an `ITravelerEventHost`.
- Data check: all 23,338 commands in the game data are of known types, and every variable that events reference
  exists (49,362 `G` references, 0 unresolved).
- Not yet: `cmd_script` ×1,553 (needs the Squirrel VM), `hpmp` ×373 and `condop` ×165 (need character stats and
  conditions), `equipop` ×5, `charainfo` ×3, `iterate` ×2 (needs object references) and `settingget` ×1. Each stops
  its event with a clear "not ported yet" error.

## 4. Known hard problems

- **3D models.** The game's live characters, gear and environments are `.mdl`, RPG-Cobo's own format, with no
  converter. Many have `.glb` originals in `_art/sources` that import directly. The rest need a `.mdl` reader.
- **Map geometry.** `.bw` is undocumented; `gen_maps.py` output (cell PNG + object list) is the readable route
  for procedurally built maps. Maps rebuilt with `environment3d` meshes need their own path.
- **Squirrel bindings.** `cmd_script` snippets reach into engine globals; each binding must reproduce the original's
  behaviour, including the return values the snippets test.

## 5. Working rules

- Temporary output and exports go to `E:\TravelerUnreal` (not committed). Source, config and docs go in this branch.
- Large binary Unreal files (`.uasset`, `.umap`) are stored with Git LFS.
- Close the Unreal editor before a command-line build (Live Coding blocks it).
