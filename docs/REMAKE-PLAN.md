# Rokugan Traveler: Unreal Engine 5.9 remake plan

This is a full remake, not a port. Nothing from the RPG-Cobo game (`main`, version 175) is loaded or interpreted at
runtime: no `map.json`, no database JSON, no event commands, no Squirrel.

**Main is inspiration only; nothing is copied from it** (the user's rule, 2026-12-13). No art, models, textures,
audio, data or dialogue lines come across. Main is where the story beats, characters, places and the feel of the game
come from; every asset and every line in this project is made new. Reading main for reference is fine.

An earlier attempt (commits `8427d12`–`d268aa5`) loaded main's data and ran its events in a C++ interpreter. That
approach was dropped on 2026-12-13 and its code removed; it stays in this branch's history.

## Ground rules

1. **Native systems.** Game state, party, inventory, battle, journal, travel and the mini-games are designed as
   Unreal C++ systems (subsystems, components, UObjects), with Blueprint where designers need it. How the original
   plays informs the design (a party of four, break and Void Points, the camera's framing), but the systems and their
   numbers are this project's own.
2. **Native content.** Items, skills, enemies, jobs and the rest are Unreal assets (Data Assets and Data Tables)
   that are authored and edited in the editor. Once an asset is made, Unreal owns it. Nothing re-syncs from `main`.
3. **Dialogue is written new.** Every conversation is written fresh as a native dialogue asset, scene by scene, keeping
   main's story beats and characters but in new words; no line is carried over verbatim. While writing each one:
   - Check it for exposition. Look for backstory dumps, characters explaining things to each other that both
     already know, and lore delivered as a wall of text.
   - Trim or rework what reads as exposition, and move real backstory and heart-to-heart beats into their own
     staged scenes: a setting that fits the pair and the place (tea house, shrine, bridge, campfire, garden,
     training yard…), with animation, camera close-ups and movement rather than two people standing still.
   - Propose new staged scenes to the user before adding them. Record every change against the original in
     `docs/dialogue/` (scene, what changed, why).
4. **Levels are designed new** for the places in the story, inspired by main's maps and keeping their bright,
   saturated look, not reproducing their layouts.
5. **All art and audio is new**: characters, portraits, environments, effects, music and sound are made for this
   project (or come from licensed libraries such as Mixamo and Unreal's own sample content), never from main.
6. **Mini-games are 3D remakes.** Every mini-game is rebuilt in 3D with Unreal assets. The original sets the rules,
   scoring and rewards; the presentation is new.
7. **Tested as it goes.** Every system gets automation tests (`Traveler.*`), run headless by `tools/run_tests.ps1`,
   and every scene is checked on screen with `tools/run_shots.ps1`.

## Phases

| # | Phase | Done when |
|---|---|---|
| 0 | Clean project, toolchain, plan | The empty module builds and the test runner works. |
| 1 | **Core framework**: game instance, game state and flags, party and characters, inventory, save and load | Tests cover flags, party changes, items and a save round trip. |
| 2 | **Dialogue system**: dialogue asset format, message window with name, bust portrait and emotion, choices, conditions and flag changes, camera and animation cues for staged scenes | A sample scene plays with choices, a portrait change, a camera cut and an emote. |
| 3 | **Exploration**: third-person movement, interaction, NPCs, doors and level travel, HD-2D-style camera and lighting | Walk the opening area, talk to NPCs, travel between two levels. |
| 4 | **Vertical slice: the opening chapter** with its levels, NPCs and rebuilt dialogue (with the exposition pass), plus its first fights | The opening plays start to finish, and its dialogue change log is reviewed by the user. |
| 5 | **Battle**: turn order, shields and weaknesses (break), Void Points, jobs and traits, enemy AI, encounters | Damage, break and turn-order tests reproduce the original numbers; the slice's fights use it. |
| 6 | **Traveler systems**: journal and quest markers, paths, companions, guests and hirelings, shops, shrines, world travel, and the special equipment rules (Mitsue's costumes and masks, clan-only gear, second-row damage) | Each system is tested and used in the slice. |
| 7 | **The rest of the story**, chapter by chapter: levels, dialogue rebuild with the exposition pass, quests | Each chapter playable, and its dialogue log reviewed. |
| 8 | **Mini-games, remade in 3D**: archery, horse race, Memory, kabuki, miko dance, chase, castle games, arena. Each is rebuilt as a full 3D game with Unreal assets (meshes, animation, VFX, UI), not a port of the 2D/RPG-Cobo version | Each playable in 3D, with rules and scoring that match the original. |
| 9 | **Polish and parity run**: play every road start to finish against the original | No missing content or blocking differences. |

## Status

**Phase 0, done 2026-12-13.** The interpreter code, the vendored Squirrel VM, the game data sync and their tests
are gone. Uncommitted Squirrel VM work from the old approach was archived to `E:\TravelerUnreal\archive\` first.

**Phase 1, in progress.** Done, with 10 passing tests (`Traveler.Core.*`):

- Content types, edited in the Unreal editor and checked by data validation: `UTravelerItemDefinition` (category,
  stack limit, price in zeni, removable or not, equip type), `UTravelerCharacterDefinition` (wearable types,
  starting equipment, start and max level) and `UTravelerNewGameDefinition` (starting party, 100 zeni, items, cap 4,
  starting level).
- `UTravelerSession`, the play-through state, with main's rules: flags; money clamped to 0..99,999,999; an 8-slot
  party (front row 0-3, second row 4-7) capped at 4 until the finale, joiners taking the first free slot and slot 0
  always leading; one stack per item with overflow lost, gear one per entry, costumes unremovable; five equipment
  slots with the accessory rule (Accessory2, then Accessory1, then replace Accessory2).
- Saving: `UTravelerSaveGame` (versioned) through `UTravelerGameSubsystem`. Loading is all or nothing: a save with
  a missing or wrong-type asset, a bad party or a different version is refused and the session is left as it was.
- One deliberate difference from the original: the last party member can't leave, so there is always a leader.

Not yet in Phase 1: character stats and levelling (they come with battle in Phase 5) and real content assets (the
first characters and items are authored with the opening chapter in Phase 4).

**Phase 2, in progress.** Done, with passing tests (`Traveler.Dialogue.*`):

- `UTravelerDialogue`, the native dialogue asset: named nodes of lines (speaker, name override, one of main's eight
  portrait emotions, text), conditional branches, choices and a next node. Lines and choices carry conditions (flag,
  item count, money, party member) and effects (flags, items, money, party). Each line can carry staging cues
  (camera, animation, move, look-at, wait, sound) for staged scenes. A `Notes` field records where the original
  scene is and what the rebuild changed. Editor validation reports broken links, empty text and incomplete
  conditions, effects or cues.
- `UTravelerDialogueRunner` plays a dialogue against the session with no visuals; the UI and staging listen to its
  events. Broken links and silent loops end the conversation with an error instead of hanging.

- Portraits: each character has an everyday set and per-outfit sets (Travel, Court, Night, Bath...) by emotion,
  with fallback to the outfit's neutral, then everyday. A dialogue names its scene's outfit; a line can override it.
- `UTravelerMessagePresenter`, the message window's logic: speaker name (or a "???" override, or narration), the
  portrait, typewriter reveal (Continue first completes the line, then moves on), and wrapping choice selection.
  2 more tests (`Traveler.Dialogue.Portraits`, `Traveler.Dialogue.MessageWindow`); 16 in all.

Not yet: the message window widget on screen, and the stage that carries out cues in a level. Both need a level to
check them in, so they come with Phase 3.

**Phase 3, in progress.** Done, with 4 more tests (`Traveler.Field.*`; 20 in all) and checked on screen in the dev
level (`/Game/Dev/Maps/Dev_Field`, built by `tools/build_dev_field.py`):

- The player character: 5 m/s walking relative to the camera, 55 cm step-up, about 2 m jumps. In-game: the 50 cm step
  lifts the player exactly 50 cm and the 1 m ledge stops them.
- The field camera uses the original's per-map camwork terms in `ATravelerLevelSettings`: yaw, 38 degrees down, a
  30 degree vertical field of view kept on any window shape, and a 15 m view height (28 m back), with the
  original's interior (8 m) and close (4.6 m) setups documented.
- Controls with the original's keys (arrows, Z, X) plus WASD, Enter/E, Space and gamepad; NPCs that talk and hide
  while their character is in the party; doors that walk or warp the player to a tagged spawn (warp checked
  in-game); the game mode picking the spawn a door asked for.
- The message window on screen: name, typed-out text, narration without a name, the choice cursor.
- Placeholder bodies (blue player, orange NPCs, darker nose for facing) until the character models arrive.
- `tools/run_shots.ps1` runs the game with timed debug commands (`TravelerWalk`, `TravelerConfirm`, `TravelerShot`,
  `TravelerReport`...) and collects screenshots, so scenes can be checked without anyone at the keyboard.

- Staging: `UTravelerStageSubsystem` carries out each line's cues (camera cut or blend to a tagged camera, walk to a
  mark, turn to face, montage, sound, pause); waiting cues hold the line back, and the camera returns to the player
  when the conversation ends. Checked in-game with the dev level's elder scene. Authoring note: blend only between
  cameras facing roughly the same way; a blend across a large turn sweeps the view through the level, so cut instead.
- Motion blur is off project-wide (the HD-2D look keeps moves sharp).

Not yet: level-to-level travel checked in-game, and the HD-2D look (that comes with real art).

**Phase 5, in progress.** The battle rules, without visuals, with 6 tests (`Traveler.Battle.*`; 26 in all):

- `UTravelerBattle`: rounds in speed order with this round's and next round's order exposed; defenders act first
  next round. Enemy shields wear down on weakness hits and break (no actions, x1.5 damage) until the start of the
  round after next. Void Points start at 1, +1 a round (not after boosting), cap 5, boost up to 3 (extra attack hits
  or multiplied skill power). Damage, evasion, criticals and variance follow the formula in the class comment, all
  seeded so battles repeat exactly.
- Data: skill and enemy definitions; characters gain base stats, growth per level and learned skills; equipment gives
  stat bonuses and weapons set the damage type.

- Story battles: a dialogue node can name an encounter fought after its lines; the conversation waits, records
  `Battle.Won` (1 or 0) for its branches, and the message window steps aside meanwhile.
- Experience: party members gain it together and level up at 10 x (L - 1) x L total (20 for level 2, 900 for 10),
  capped at each character's max level. 2 more tests; 28 in all.

- Items (consumables restore HP/MP from the session's inventory) and fleeing (50% + 2 per point of speed lead,
  10-90%; story encounters can forbid it).
- `UTravelerBattleSubsystem` runs battles in the level (from dialogue or directly), pays a win's experience and
  money once, shows the result until dismissed, then hands the result back to the conversation.
- `UTravelerBattleMenu` (command, skill, item, target; boost with left/right; back) and the battle screen widget:
  log, this and next round's order, enemies' guard and discovered weaknesses (shared by foes of the same kind),
  the menu with greyed-out choices, and the party's HP, MP and Void Points. Checked in-game: a boosted Long Lunge
  broke and felled a goblin. 2 more tests; 30 in all.

Not yet: status effects, a 3D battle stage (needs art), and a game-over screen for lost field battles.

**Phase 4, in progress (Natsuko's road, Chapter 1).**

- Dialogue: S01 and S02 written new with the exposition pass, plus the new Lamplight scene
  (`docs/dialogue/crab-ch1.md`; structure approved, new wording awaiting the user's look).
- `tools/build_crab_ch1.py` builds the opening: the cast (Natsuko, Ryoichi, Sachiko, Tomoe) with stats, weapons and a
  skill each; the goblin raid (raiders and the goblin in a straw hat, no fleeing); S01 and S02 as dialogue assets
  with camera cuts, look-ats, party joins for the raid and a retry if it's lost; and greybox levels: the Kaiu Wall
  watchtower at night (torch pools, moonlight) and Tomoe's lamplit office.
- `ATravelerSceneTrigger` plays a scene on level start or on walking in, once (done flag), when its required flag is
  set, and can move the story to another level. Title-card lines show over the scene.
- Checked by a hands-free play-through: title card, the Wall dialogue, the raid fought with the three of them, the
  aftermath, travel to the office, and S02 to the end.
- Planned cinematics: `docs/cinematics.md`.

- Cinematics: a `Sequence` staging cue plays a Level Sequence (holding its last frame, or holding the line back when
  it waits); confirm skips it. The first one, the cold open's crane along the Wall (`SEQ_ColdOpen_Wall`), is authored
  by the chapter builder and plays under the title card.

- Hoshi-no-Ichi (`tools/build_crab_ch1_town.py`, sharing `tools/ue_common.py`): S03 on arrival, townsfolk who
  each count toward the quarry objective (three opens it), Satomi's optional scene, S04 at the quarry camp (the
  wrestle is a chance roll, and after two losses Gonta lets her win, until the Sumai mini-game exists), the inn
  (Lamplight and the theft start when Natsuko rests), and the night coast road (three examine clues, Squeak at the
  cave mouth). Checked by a scripted play-through from the town to "Follow Squeak into the egg caves."
- New pieces: journal objectives (saved, shown in the field), examine spots, a chance condition, scene triggers that
  start as soon as they're ready, and debug commands to set flags and play scenes.

Not yet: portraits and 3D characters (waiting on the user's assets), rain, the rooftop-chase cinematic, a staging
cue to show and hide things (so the lamp really goes out), and the second half of the chapter (the egg caves, the
boss, the dawn, back to the Wall).

## Working rules

- Temporary output and exports go to `E:\TravelerUnreal` (not committed). Source, config, assets and docs go in this
  branch.
- Large binary Unreal files (`.uasset`, `.umap`) are stored with Git LFS.
