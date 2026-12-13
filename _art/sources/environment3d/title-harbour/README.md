# Title harbour (M000)

On 2026-12-12 the user asked for a new title screen: "let's use [a] slow water bay ... should be grand and animated,
nice to just kinda stare at while at start menu." This folder holds an original harbour city on a calm dusk bay,
in the spirit of a hand-painted map. It contains no text and no published layout.

## Scene

- **Bay.** A calm basin opens to the sea past a headland. The water is one animated surface
  (`title_harbour_water`). Its vertex colours run from jade shallows to deep blue-teal, with a warm band where the
  low sun crosses the water. The `title_harbour_bay00`–`31` ripple sequence is generated in `harbour_mesh.water_frames`.
  It tiles in space, loops in time over 26 s, and is grey, so the vertex colour supplies the hue.
- **City (`title_harbour_town`).** About 370 buildings in the Crab-town recipe: a stone plinth, plaster walls, dark
  timber posts and beams, koshi lattice, and lit shoji at about 60 % of houses (an emissive `glow` material). Most
  have fitted hipped kawara roofs with course lines, fascia, ridge cap and end tiles. Some have gable roofs, and some
  two-storey shops have a pent eave. White kura warehouses line the quays. The buildings sit on rotated street grids
  in two districts, a west quarter and a north quarter, terraced up the hills behind 3 m stone faces. The block
  interiors are gardens.
- **Landmarks.**
  - A castle on the north hill: an ishigaki platform, a three-tier keep, four turrets and a wall.
  - A walled temple on the north-west hill: a vermilion hall with a copper roof, plus a pagoda and a torii.
  - A shrine islet reached by an arched vermilion bridge, with a great torii standing in the water before it.
  - Pagoda watchtowers on the headland tip and at the breakwater head.
- **Wharves.** Wooden piers on piles, some with T-heads, run from both quays. Arched bridges, vermilion or dark,
  cross the canals.
- **Land (`title_harbour_land`).** A heightfield on a variable grid: 2 m cells near the city, up to 12 m at the
  mountains. It is vertex-coloured on the shared `rs1_detail_*` textures. The palette covers paved streets and quays,
  gardens, forest, cliff and mountain rock, sand and the sea bed. The colour field is pushed away from grey by 1.35x.
- **Forest (`title_harbour_forest`).** 5,200 low-poly pine and garden crowns on the hills and among the houses. City
  gardens include cherry and maple colours.
- **Existing models placed** (resolved from the pack):
  - Buildings and gates: `isawa_air_observatory` (three pagodas) and `hida_mountain_shrine_torii` (two).
  - Trees: `castle_diorama_matsu`, `coast_pine`, `yr400_prop_pine` and `capital_cherry`.
  - Lanterns: `coast_lantern` along the quays and piers.
  - Boats: `crane_junk_story_deck` (the big junk at the main pier), `crane_sea_junk` (two), `tortoise_prop_sampan`,
    `yr400_prop_sampan` and `floating_flowers_work_skiff`.
- **New boats** (original): `title_harbour_junk` (three masts), `title_harbour_fisher` and `title_harbour_skiff`. Each
  has a lofted hull and tan battened lug sails, which are slightly emissive so they glow when backlit.

## Animation

- **Water.** The ripple sequence rolls over 26 s (`waterSequence`).
- **Boats (environment-kit change).** The 81 boats ride the swell: a bob, a roll and a pitch on their own periods.
  Five sail slow ellipses round the bay, bow along the course, taking 200–640 s per loop. The row field is `boats`.
- **Lanterns.** The 14 `poolLights` at the quays, castle, temple and shrine flicker with the existing kit pulse.
- **Camera.** The autoexec page plays a 14 s reveal, then three mirror-repeat drifts with ease in-out and periods of
  60, 52 and 42 s. One is a 17° orbit about the bay, one a 30 m slide of the focus, and one a 4° tilt with a slight
  zoom. Because the periods are unrelated, the view never visibly repeats and never stops.

## Environment kit change (`plugin/rokugan/RokuganEnvironmentKit.sk`)

The change is small and only applies to rows that use these fields:

- `row["boats"]`: `[model,x,y,z,scale,yaw, bob m, roll rad, period s, phase]`. An optional 11th field,
  `[cx,cz,rx,rz,seconds,phase]`, sails the boat round an ellipse. Negative seconds sail it the other way. Bows point +x.
  This is `rideSwell`, run every frame.
- `row["camera"]`: `[near, far]`. This sets the camerawork clip range each frame. The default is 0.1–100 m, which
  would cut off the vista. M000 uses `[1.5, 1100]`.

## Light and haze

- **Preset `rt_title_harbour_dusk`** (in `resource/renderset.json`):
  - A soft gold key light from the east at 24°, with 700 m shadows.
  - A mild cool IBL fill.
  - Warm amber haze that starts at 220 m, for deep focus and soft aerial perspective.
  - No DOF blur.
- **Backdrop.** A painted dusk panorama at `resource/mapbg/title_harbour_dusk.webp`.
- **Weather.** The engine's `cloud` weather was tried and dropped: it drew a hard straight shadow edge across the
  city.
- **Colour tuning.** An orange key with a blue fill cancelled the greens and teals to grey, at a pixel saturation of
  about 0.1. `measure.py` gives the numbers. The receipts are the `title_v5`–`title_v7` captures.

## Files

- **Generator**:
  - `build_title_harbour.py` builds into `stage/`.
  - `harbour_mesh.py` holds the mesh writer and the texture recipes.
  - `install_title_harbour.py --all` installs.
  - `capture_title.py TAG` captures through the test player.
  - `measure.py` gives region colour statistics.
- **Install**:
  - The staged models and textures go to `resource/native_environment` (all named `title_harbour_*`), and the
    backdrop goes to `resource/mapbg`.
  - The `M000` row is written to `native_environment/index.json`, and the preset to `renderset.json`.
  - `data/map.json` M000 gets targeted edits only: `bg`, `rsetid`, `weather`, the camera marker, and the autoexec
    page's `cmd_cammot` commands. Every other command of the page is unchanged, and the install verifies that every
    other map parses unchanged.
- **Undo.** The first receipt, `receipts/install-20261212-160926.json`, holds the original M000 text block
  (`map_M000_block_before`) and confirms that `row_before` was null (M000 had no row). To revert:
  1. Put that block back.
  2. Delete the `M000` key from the index.
  3. Remove the preset.
