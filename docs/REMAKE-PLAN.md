# Rokugan Traveler: Unreal Engine 5.9 remake plan

This is a full remake, not a port. Nothing from the RPG-Cobo game (`main`, version 175) is loaded or interpreted at
runtime: no `map.json`, no database JSON, no event commands, no Squirrel. `main` is the design reference for story,
world, characters, systems and balance. Everything in this project is built natively in Unreal.

An earlier attempt (commits `8427d12`–`d268aa5`) loaded main's data and ran its events in a C++ interpreter. That
approach was dropped on 2026-12-13 and its code removed; it stays in this branch's history.

## Ground rules

1. **Native systems.** Game state, party, inventory, battle, journal, travel and the mini-games are designed as
   Unreal C++ systems (subsystems, components, UObjects), with Blueprint where designers need it. The original code
   decides behaviour and numbers, not structure.
2. **Native content.** Items, skills, enemies, jobs and the rest are Unreal assets (Data Assets and Data Tables)
   that are authored and edited in the editor. Once an asset is made, Unreal owns it. Nothing re-syncs from `main`.
3. **Dialogue is rebuilt, not copied.** Every conversation is re-authored as a native dialogue asset, scene by scene,
   using main's script as the reference. While rebuilding each one:
   - Check it for exposition. Look for backstory dumps, characters explaining things to each other that both
     already know, and lore delivered as a wall of text.
   - Trim or rework what reads as exposition, and move real backstory and heart-to-heart beats into their own
     staged scenes: a setting that fits the pair and the place (tea house, shrine, bridge, campfire, garden,
     training yard…), with animation, camera close-ups and movement rather than two people standing still.
   - Propose new staged scenes to the user before adding them. Record every change against the original in
     `docs/dialogue/` (scene, what changed, why).
4. **Levels are built in the editor** from Traveler's map layouts as reference, using the environment meshes and the
   bright, saturated look of the rebuilt 3D maps on `main`.
5. **Art and audio are reused where they hold up**: `.glb` models, music, sound and portraits come from
   `tools/export_easy.py` and are imported as Unreal assets. Animation uses Mixamo clips where needed.
6. **Mini-games are 3D remakes.** Every mini-game is rebuilt in 3D with Unreal assets. The original sets the rules,
   scoring and rewards; the presentation is new.
7. **Tested as it goes.** Every system gets automation tests (`Traveler.*`), run headless by `tools/run_tests.ps1`.
   Numbers that must match the original (damage, break, prices, experience) are tested against values worked out
   from main's formulas.

## Phases

| # | Phase | Done when |
|---|---|---|
| 0 | Clean project, toolchain, plan | The empty module builds and the test runner works. |
| 1 | **Core framework**: game instance, game state and flags, party and characters, inventory, save and load | Tests cover flags, party changes, items and a save round trip. |
| 2 | **Dialogue system**: dialogue asset format, message window with name, bust portrait and emotion, choices, conditions and flag changes, camera and animation cues for staged scenes | A sample scene plays with choices, a portrait change, a camera cut and an emote. |
| 3 | **Exploration**: third-person movement, interaction, NPCs, doors and level travel, HD-2D-style camera and lighting | Walk the opening area, talk to NPCs, travel between two levels. |
| 4 | **Vertical slice: the opening chapter** with its levels, NPCs and rebuilt dialogue (with the exposition pass), plus its first fights | The opening plays start to finish, and its dialogue change log is reviewed by the user. |
| 5 | **Battle**: turn order, shields and weaknesses (break), Void Points, jobs and traits, enemy AI, encounters | Damage, break and turn-order tests reproduce the original numbers; the slice's fights use it. |
| 6 | **Traveler systems**: journal and quest markers, paths, companions, guests and hirelings, shops, shrines, world travel | Each system is tested and used in the slice. |
| 7 | **The rest of the story**, chapter by chapter: levels, dialogue rebuild with the exposition pass, quests | Each chapter playable, and its dialogue log reviewed. |
| 8 | **Mini-games, remade in 3D**: archery, horse race, Memory, kabuki, miko dance, chase, castle games, arena. Each is rebuilt as a full 3D game with Unreal assets (meshes, animation, VFX, UI), not a port of the 2D/RPG-Cobo version | Each playable in 3D, with rules and scoring that match the original. |
| 9 | **Polish and parity run**: play every road start to finish against the original | No missing content or blocking differences. |

## Status

**Phase 0, in progress (2026-12-13).** The interpreter code, the vendored Squirrel VM, the game data sync and their
tests are gone, leaving an empty `RokuganTraveler` module, which builds. The test runner is confirmed with the
first Phase 1 test (it reports failure when there are no tests). Uncommitted Squirrel VM work from the old approach was
archived to `E:\TravelerUnreal\archive\` before it was removed.

## Working rules

- Temporary output and exports go to `E:\TravelerUnreal` (not committed). Source, config, assets and docs go in this
  branch.
- Large binary Unreal files (`.uasset`, `.umap`) are stored with Git LFS.
