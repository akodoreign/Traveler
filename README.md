# Rokugan Traveler

An unofficial, non-commercial **Legend of the Five Rings** fan JRPG in the style of *Octopath Traveler*: eight
travelers, eight roads, one empire. HD-2D pixel-art characters walk voxel maps of Rokugan, and every road ends on the
Plains of Thunder, where the travelers finally meet.

Built with the RPG-Cobo engine. **Alpha** — playable from the first chapter of every road to the
finale and post-game, and still being tested and polished.

## Screenshots

| Turn-based battles | Life on the road |
|---|---|
| ![Travelers face a straw-hat fighter in a turn-based battle](docs/screenshots/battle.png) | ![A traveler stops at a roadside noodle stall](docs/screenshots/roadside.png) |
| **A kabuki performance** | **Faces of the Court** |
| ![A kabuki performance in progress](docs/screenshots/kabuki.png) | ![A portrait-matching game featuring faces of the court](docs/screenshots/memory.png) |
| **Miko dance** | |
| ![A shrine maiden performs a dance before an audience](docs/screenshots/miko-dance.png) | |

---

## The eight travelers

| Traveler | Clan | |
|---|---|---|
| Hiruma Natsuko | Crab | a scout of the Kaiu Wall |
| Kakita Rensei | Crane | a duelist of the Kakita Academy |
| Kitsuki Gendo | Dragon | a magistrate who follows the evidence |
| Akodo Shizue | Lion | a tactician |
| Isawa Haruki | Phoenix | a shugenja |
| Shosuro Mitsue | Scorpion | a shinobi of many faces |
| Ide Tamotsu | Unicorn | a diplomat and merchant |
| Sayo | Ronin | a ronin's daughter and herbalist |

Each road is four chapters. Pick a traveler, walk their road, and at its end choose the next. When all eight roads are
walked, the finale opens — and after it, a post-game in the deep Shadowlands.

## Features

- **Turn-based battles** with shields and weaknesses, Void Points (VP) to boost attacks and spells, and per-clan
  battle styles. Each traveler has a school, techniques and Insight Ranks.
- **Jobs and traits** — each traveler's own job, plus generic jobs unlocked through side quests (Yojimbo, Courtier,
  Sergeant, Sohei, Champion). Wear a job and up to four traits.
- **Companions, guests and hirelings** — story companions fight beside you; guests answer the Support call once a
  round; hirelings stand in the back row for a few charges.
- **A world to wander** — connecting roads between the clans' lands, side caves of every difficulty, side quests,
  odd jobs, shops and shrines to rest and save.
- **Clan castles** — twelve full-map grounds districts in a 3-by-4 grid, from reception through the courtyard garden
  to a four-floor keep, with walkable stairs, open upper-floor stairwells with descending treads, visible indoor doorways,
  clan-themed gardens and four residents' fetch errands per castle (32 total): seals, incense, court supplies and
  council records. Stair arrivals land clear of the opening on the next floor.
  Grounds entrances are marked in the castle towns; existing story halls keep their original routes. Kyuden Togashi's
  grounds open after the garden audience, and ruined or besieged story locations retain their encounter layouts.
- **Town and island districts** — 23 additional town wards, each with a full-sized walkable map, local residents,
  visible building entrances and an enterable inn; five established islands gain new shore wards and errands, and six
  Crane-coast islets become explorable stops with docks, return sailing and resident errands. Existing island landings
  remain story-gated.
- **Journal, quest markers and key items** — track a story objective or side quest, and a floating star shows the way.
  Small yellow stars mark available quest givers; blue stars mark accepted work. Fetch items flash on the ground, enter
  the Key Items inventory when collected, and are handed back to their giver to finish the errand.
  Journal filters show counts for available, story, side, training, completed and all entries. Available includes
  eligible quests for the current party and shared quests only when their current target map has been visited and is
  reachable: the giver before acceptance and after the task, or the task location while it is in progress. The current
  story objective appears when its marker location has been visited and is reachable.
- **Winter Court mini-games** — the archery contest, a horse race, and a game of Memory with the court's faces.
- **Original soundtrack** in a medieval Japanese style, and portraits for every speaking character.
- **Update / Verify** from the title screen keeps your copy current with this repository.

---

## How to play (Windows)

1. Download this repository (**Code → Download ZIP**, or `git clone`) and unpack it anywhere.
2. Double-click **`Play Rokugan Traveler.bat`**.
3. Choose **New Game**. Start the story or follow Togashi Yosai's optional voiced lesson, then pick your traveler.

During the lesson, follow the prompt beside Yosai's name. The west gate opens when he sends you to the practice road.
After Yosai finishes speaking, hold **Delete** or **View/Select** on a controller to skip to the story.

If the window closes or stays black, try **Play Traveler - Laptop.bat** from the extracted game
folder. It starts windowed at 960×540 or smaller, uses low graphics and skips cached shaders.
After the game closes, the launcher leaves **Traveler-startup.txt** beside the batch file.
For troubleshooting, share the last few lines after checking for personal folder names.
The in-game updater skips batch files, so keep the launcher from the ZIP.

Use **Update / Verify** on the title screen to fetch the latest version later. A yellow notice on the title screen tells
you when one is available.

**Packaging change:** If you have an older copy with loose native assets, please download and extract a fresh ZIP.
The new copy uses asset packs; updating the old copy does not remove its obsolete files.

**Controls** (keyboard; a gamepad works too): arrow keys move, **Z** confirm / talk, **X** back / jump, **C** menu,
**Esc** pause. Save at shrines, waystones and inns.

The C menu and its item, journal, skill, equipment, job, formation, save and configuration screens use RPG-Cobo's
native controls with ink-and-gold panels and lacquer selections. The submenu styling applies only while the C menu
is open, so shared screens such as the title configuration and shop retain their own appearance. The main menu's
button layouts can be rebuilt with `python -E tools/style_main_menu.py`.

See `HOW TO PLAY.txt` for more, and `NOTES.md` for the full development log.

---

## Packed native assets

Native models, animations, materials and textures are stored in the active
`_tools\rpgcobo-tool\project\rtpacks` generation. Packed assets take precedence
over same-named loose files. To change a packed asset, extract
it to a separate overlay with `tools\rt_packs.py extract`, edit it there, and
build a new generation with `build --previous ... --overlay`. Put additions in
that overlay; use `--remove-list` for deliberate removals. Never edit a pack
in place. See [the pack guide](docs/asset-pack-prototype.md) for commands,
verification, compatibility, and recoverable cleanup.

---

## License and notices

- The project's own code, tools and original assets are released under the **Apache License 2.0** (`LICENSE`).
- **Legend of the Five Rings** — its setting, clans, characters and story material — belongs to its rights holders and
  is **not** licensed here. This is a non-commercial fan project, not affiliated with or endorsed by them.
- RPG-Cobo and its stock assets are Apache-2.0, by their authors.
- Sprites and portraits were generated locally with AI image models; see `NOTICE.md` for details and terms.

| Part of the game | Made with | Licence |
|---|---|---|
| Code, tools, maps, own models | this project | Apache-2.0 |
| Engine and stock assets | RPG-Cobo | Apache-2.0 |
| Music | our own scripts and layering system (`tools/gen_music.py`) | Apache-2.0 |
| Real drum and string hits in the kabuki and miko dance music | Freesound: klemmy (CC BY 3.0), sandyrb (CC BY 4.0), others CC0 | see `NOTICE.md` |
| Voices | invented voices from Qwen3-TTS, spoken by Step-Audio-EditX and VoxCPM2 | Apache-2.0 |
| Sprites and portraits | WAI-Illustrious SDXL, Pixel-Art-XL | OpenRAIL-M |
| Painted backdrops | Z-Image Turbo | Apache-2.0 |
| Textures | ambientCG, Poly Haven | CC0 |
| Some creatures, heads, weapons and furniture | started in Tencent Hunyuan3D 2.0, reworked here | Tencent community licence; excludes the EU, the UK and South Korea |
| Font | Source Han Sans | SIL OFL 1.1 |

Full details: `NOTICE.md`. Voices and music are free and clear for release: `docs/AUDIO_RELEASE_CLEARANCE.md`.

---

## Support

This game is free and always will be. If you enjoy it and want to support me, you can
[buy me a coffee](https://buymeacoffee.com/akodoreign) — no strings attached, and thank you either way.
