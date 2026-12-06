# Traveler environment rebuild

This directory holds the ComfyUI recipes, accepted material references, editable voxel sources, map layouts and native capture scripts. The game loads the published meshes and textures from `_tools/rpgcobo-tool/project/resource/native_environment`. The environment index binds assets to specific maps and `RokuganEnvironmentKit.sk` handles motion in the game scene.

## Map acceptance

The goal is a beautiful game that plays well. Review each rebuilt map from the in-game camera in 4K daylight and in its intended lighting when different. Check rich clan palettes, clean materials, grounded props, clear NPC placements, and readable openings with real depth. Walk the key approaches and both directions through authored transitions. Exercise story locks and verify that exits and arrival points meet their visible openings. Send maps with unfinished art or broken travel back for rework.

## Texture replacements

Use [ambientCG](https://ambientcg.com/) as a source for future texture replacements; its assets are [CC0](https://docs.ambientcg.com/license/). Select and fit the appropriate material during each map rebuild, and inspect it in gameplay lighting. Rebuilt maps with native terrain use their own materials, so replacing an engine voxel tile does not replace those surfaces automatically.

The Shiro Izumida map-room backdrop uses the tonemapped 2K panorama from [IndoorEnvironmentHDRI004](https://ambientcg.com/a/IndoorEnvironmentHDRI004). Its source is retained in `surface_sources`; `build_dragon_quest_dungeons.py` prepares the packed preview texture.

When replacing an animated material, preserve its animation: use an appropriate animated source or generate a matching seamless frame sequence from the replacement. Do not substitute a single static image for an existing water or other animated surface.

The original engine `grass1` tile uses the user's chosen [Grass004](https://ambientcg.com/view?id=Grass004). Its color, OpenGL normal, and roughness source maps are in `surface_sources/ambientcg_Grass004_1K_*.jpg`. `python -E tools/install_ambient_grass.py` installs an 8×8 color-sampled version for the legacy voxel tile; `gen_terrain_tex.py` reapplies it after regenerating the legacy terrain. Retain the full-resolution maps for native terrain in future map rebuilds.

The Cakon hut and shrine roofs use [ThatchedRoof001A](https://ambientcg.com/view?id=ThatchedRoof001A). Its color, OpenGL normal, and roughness maps are retained in `surface_sources/ambientcg_ThatchedRoof001A_1K_*.jpg`; `cakon_huts.py` regenerates the published color texture from the source. These meshes currently use the color map only.

Selected native building finishes use [Planks023A](https://ambientcg.com/a/Planks023A), [Wood051](https://ambientcg.com/a/Wood051), [WoodFloor043](https://ambientcg.com/a/WoodFloor043), [Plaster001](https://ambientcg.com/a/Plaster001), [Paper002](https://ambientcg.com/a/Paper002), [RoofingTiles006](https://ambientcg.com/a/RoofingTiles006), [Rock001](https://ambientcg.com/a/Rock001), and [PavingStones127](https://ambientcg.com/a/PavingStones127). Their source maps are retained in `surface_sources`. After publishing or grading these assets, run `python -E _art/sources/environment3d/ambient_buildings.py` to reapply the explicitly listed finishes and their published variants. Selected builders also regenerate their own finishes. Roof and slate colors include the source occlusion map because these meshes do not use a normal map.

The same installer assigns separate wood, rail and plaster textures to the six Hoshi room meshes and separate timber and stone to the Dragon mountain buildings and entrance, without changing their shared furniture, prop or sign materials. Reapply it after rebuilding or grading those meshes.

Selected legacy building roofs, wall faces, floor tops, exterior doors and pillar shafts sample ambientCG materials using their existing palette indices. Reapply them after regenerating their respective packs with `python -E tools/install_ambient_roofs.py`, `python -E tools/install_ambient_walls.py`, `python -E tools/install_ambient_floors.py`, `python -E tools/install_ambient_doors.py`, and `python -E tools/install_ambient_columns.py`. The selective installers use the preserved `legacy_wall1_source.vox`, `legacy_pave1_source.vox`, `legacy_exdoor1_source.vox`, and `legacy_column1_source.vox` snapshots to identify original surfaces and validate geometry. Other legacy building components remain to be assessed. Map-specific shared palettes can render newly allocated indices incorrectly; validate existing material ramps and inspect compiled maps in game before expanding these installers.

Selected Iuchi maps use textured 3D birches, maples, pines and andon in place of their voxel versions. After rebuilding those rows, reapply `upgrade_iuchi_props.py` with the Comfy 3D Python environment. It preserves placement transforms and other row fields and refuses conflicting asset files or missing expected scenery. M399, M400 and M403 were inspected in the game; M391's automatic story transition prevented its preview and still needs visual review.

## Published passes

| Maps | Stage |
| --- | --- |
| M102, M105, M811 | Coast Road day, night and battle. Replaced the original roadside props, including the Egg Caves facade. Added shoreline surfaces, wind-driven grass and flowers, and a recessed, walkable cave entrance in the day and night maps. Default surf takes 7.6 seconds per cycle. Storm assets use a separate 1.45-second cycle when a map opts in. |
| M103 | Hoshi-no-Ichi street and harbor pass. Kiyo serves from behind the counter and Taneo sits at his table. New cedar doors distinguish accessible rooms from decorative facades. Fitted stone stoops bridge the height of the thresholds in the render. The optional storehouse opens when the player takes the key from Kanbe's lacquer box. |
| M104, M812 | Old Quarry approach and combat ground. New cut stone and scree, real open-front canvas shelters with moving flaps, and replacement pine and quarry stone props. Story and encounter event data were compared before publication. |
| M100, M101, M810 | Kaiu Wall dry-stone masonry, cedar, plaster and kawara. Replaced twenty stock fixtures with seventeen animated braziers and three new straw training targets. The garrison also uses the interactive-door visual rule. |
| M120 | Larger Hoshi inn with a reception counter, hearth seating, separate sleeping bays, futons, and paper lamps. The original room service and chapter scene keep their event IDs. |
| M121 | Rebuilt Hoshi equipment shop with new cloth-lined cedar display racks and original Hunyuan shop models for wrapped wares and lacquered display armor. The original clerk and return door remain accessible. |
| M122 | Rebuilt coastal goods shop with a cedar counter, two aisles, three open stock racks, paper andon and locally generated lacquered trade chests and salt sacks. The original clerk and street exit retain their event IDs. |
| M123 | Enlarged Satomi tea room with shoji divisions, tall panels, an ink-wash scroll, woven tatami, low tables, locally rendered ceramics and an irori. Satomi and both original route events retain their IDs and positions. |
| M124 | Rebuilt Kanbe's magistrate office with a cedar hearing desk, waiting benches, shelves of tied case files, new inkstone, lockboxes, and paper andon. The original Kanbe and return events retain their IDs and positions. |
| M125 | Rebuilt Hoshi storehouse with a larger raised-board floor, clay infill, timber framing, slatted vents, racks, tied rice bales, jars and three quietly lit andon. The return and loot event IDs are preserved. The fitted chest opens when its existing loot event succeeds. |
| M130–M133, M813 | Egg Caves limestone and silt surfaces, underground pool, fitted calcite formations and new woven nests. Recompiled M130 to remove the four placeholder flowers. The original M130 events and world collision volumes were compared before publication. |
| M212, M236 | Exposed and submerged versions of the Crane–Crab land bridge. Both shores enter the submerged version. The existing choice to wait moves the party to the same shore of the exposed version. Water rolls gently, and the original low-water encounters and tide-pool events keep their IDs. A future time system can select the two registered maps. |
| M384, M385, M386, M873, M874 | Tamori's Furnace, ash-shrines, crater and two combat backdrops. Burnt volcanic ground and basalt modules share a visual style. Existing lava pools use a 24-frame flow. The battle tributary passes through the gap between formations and carries voxel spatter. Underlying encounter and story data was retained. |
| M437, M894 | Oracle's mountain pilgrim road and its arena. Existing pools are animated. The original lava-tube interaction is at an actual passage under a basalt roof. The arena uses a small tributary. |
| M345–M349, M861 | Bayushi memorial garden, fitted Willow Teahouse, castle town, Traitor Grove road, Shutai and its linked grove arena. Three koi swim independently through the pond beside a tested lacquered bridge. The teahouse retains Norie, the attendant and story commands. An eastbound native walk entered both the grove and Shutai through their west approaches. |
| M350, M351 | River of Gold road and Kudo waterfront. The river and district stream use a gentle 9.2-second animated current. New working docks, boats, reed beds, bridge rails, shop signs, fish stall, and yellow quarantine banner distinguish both parts of town. Ajar modelled doors follow the three accessible rooms. The eastward road lands at the west gate in live play. |
| M352–M354 | Kitsune Hall, Mantis guest house, and Dreaming Carp. Restaged the Fox household's covered meal, the Mantis chart desk and records, and the inn's sake racks and bedding. Native tests ran all three street-to-room-to-street round trips. Removed only old decorative furniture and lights from the event lists. |
| M355–M358, M862–M864 | Kudo river crossing and West Marsh. A traversable stone ford leads to the drifting barge, willows, Miya casket, and reshaped ritual pool. Water and reeds move through the native environment runtime. The four exploration maps preserve their story events. Native tests walked through the west transition and rendered all three combat versions. |
| M359–M361, M865 | Plains road, Hisatu Kensu hot springs, City of Masks approach, and the rice paddy arena. New granite and meadow surfaces, original rice sprouts in the flooded paddies, spring stones and bathhouse supplies, and fitted stoops and ajar doors on the inn and trader. Both doors led to their rooms on foot. |
| M362, M364, M866 | City of Masks exterior pass. The Hospitality District has a gate on the eastbound route, new lanterns, shop signs, and a fitted Sweet Cup door. The Merchant District has open red-cloth stalls and new mask displays. Native tests entered Kamen on the west side and walked into the Sweet Cup. The city combat stage uses the same pavement and awnings. |
| M363, M365–M367, M867–M868 | The Sweet Cup back room, Sun Temple, Sewn-Face Shrine, and Monastery of the Silent Self use original voxel furniture, reliquaries, stonework, and paper lanterns. Both temple arenas ran in live combat. The Sweet Cup route was walked from the pre-city plain into the furnished back room and back out to the street. |
| M368–M372, M374–M378, M869–M871 | Ojatara road, Buried Leaves and its tribunal, Soshi camp, Shioden, Yotomo bell hill, Perfume Petal Blossom, the Nihime household, the grave path, dusk road and three arenas. Open indigo and oxblood refugee shelters and a cream command canopy use separate timber frames and cloth. Smooth ground variation replaces the repeating earth pattern. Both furnished room routes were traversed in both directions. |
| M458 | Wider Fallen Road with a winding main route, detours to supplies, tainted pools, shale banks, a textured scout waymarker, and a broken cart. Entry from the gate and the shifting-waste approach retain their original command sequences. |
| M459, M465–M469 | Six Shifting Waste states with winding paths, shale banks, tainted ground, dead cedars and ruined shrines. All four entries and both treasure detours connect to the trail. The chant, wrong-turn behavior, and the double-south reset retain their original commands. |
| M460 | Expanded postgame Hiruma road with an uphill trail, switchbacks, impassable shale banks, pockets of tainted ground, and detours to supplies and the waystone. Two brambles part when Natsuko discovers the castle approach. The return from M461 lands on the climb. |
| M461–M463, M808 | Shiro Hiruma's outer bailey, ancestral keep, lord's hall and combat version use scorched cedar, stone ruins, torn standards and open temple architecture. The new gateway sits on the existing east transition. The open altar replaces 22 legacy solids and lamps without changing the 78 story and map events. Native runs reached the keep and interacted with the tablets. |
| M171–M177 | Chapter Three's Shadowlands march has a rope bridge over the tar chasm, fire and spatter beneath a roots-up obsidian grove, 85 swaying poppy groups, a broken watchpost and coliseum, and ash-bank detours on the road home. All seven native worlds were recompiled. The route audit preserves all previously reachable story points and original event data. |
| M457, M991 | Shinomen courtyard, wall tunnel and Kaiu smithy. The open gate has a stone roof and lanterns over a walkable passage into the Fallen Road. The separate forge room retains the original shop and return portal and replaces generic display props with the working hearth and anvil. The game traversed both routes. |
| M817, M818 | The Shadowlands and Road Home battle worlds have pitch pools, burnt stumps, bone fragments, wall-side supplies and watchfires outside the formations. Both stages rendered in live combat. |
| M555 | Kyuden Doji's north-garden theatre has a cypress deck, hanamichi, stage steps, fitted curtain and lanterns. The four original acts use interchangeable Court, Mirror, Blade, and Title sets. Two opaque wood-and-paper panels fully cover the stage for changes. Audience, actors and story trigger keep their event IDs. |

The repository-wide scope is recorded in `inventory/map-catalog.csv` and `inventory/voxel-catalog.csv`. The initial scan counted 697 map worlds and 620 existing environment voxel models. These counts include registered content, debug worlds and legacy stock models. Use the location and existing event data to identify which replacement belongs on each map.

Where the story places an entrance in a cliff, cut a walkable passage into the actual world, leave room for the party under the roof, and expose the floor and sidewalls deep enough to see inside. Keep the entrance interaction reachable from the approach. The first cuts span seven blocks at the mouth and extend fourteen blocks into the rock. Their day and night layouts use the same footprint.

The native playtest walked under the roof on M102, M105 and M437. The unlocked Egg Caves portal spans the passage beneath the roof on the day and night maps. Both routes reach M130 on a forward walk. Compact door portals stay active outside the camera view and have a clearance gap at their return landings. The trigger changes live in the map event data and its generator. `recessed-caves-world-build.json` records the terrain build.

When a continuous road crosses a boundary, land on the opposite edge of the next map. The eastbound road from M350 now enters Kudo from the west along a raised lane between the docks. The Kudo market ward retains its original north entrance. `tools/edgecheck.py M350 M351 M640` reports no mismatches in this connection. The first wider Scorpion audit identified four other directed transitions that need separate review with their adjoining trail or cave layouts.

The four M555 set models share a deck origin at [37.25, 2.50, 29.75] in world units. The two transition panels are 9.10 m wide and 6.35 m high. Their centers close to x=32.75 and x=41.75 at z=27.70. The palace frame for The Title occupies the back of the deck. The Blade set leaves the central and audience-right confrontation area clear. Use `kabuki-set-layout.json` for the prop layout.

Fit an ajar door to an actual entrance event. Its visibility follows that event's real unlock requirements. Fit closed leaves to decorative facades. Match each stone stoop to the facade sill and the grade directly outside. For the rebuilt interiors, choose construction and furnishings for the room's purpose and keep the story events and aisle in place. The shared small candlestick model `candle1` now uses two new paper lantern shapes for its lit and unlit states. Dedicated candle and torch variants use their original models until their themed passes.

## Rebuild and verify

1. Run the matching Comfy recipe. Use the receipts to recover jobs already queued. Hunyuan jobs are local to port 8189 and image jobs use port 8188.
2. Run the matching `build_*.py` script with the Traveler worktree path. Recipes importing Trimesh and SciPy use the local Comfy 3D Python environment. Run Coast surface prep first on a fresh staging folder to supply the shared textures, fixtures and environment index.
3. Run `build_cave_entrance.py` after both the Coast and Oracle recipes. It uses the world generator's playable tunnel cut to rebuild the exposed rock surfaces. Copy the generated native meshes, textures and referenced entries to the production resource folder. Preserve entries from the other maps. If a map's physical layout changes, compare the existing event data and navigable entrances before compiling its world file.
4. Run `run_preview.py <Traveler worktree> <map id>` to render the game scene at native 3840×2160. `--waves` captures extra animation frames for Coast Road or the Furnace battle. `--entrance` walks a party underneath the new cave roof before capturing. The script launches its own test game and waits for other engine sessions to release the single-instance lock.

## Architecture references

- Coastal service buildings and ordinary timber, wells and household objects. [Ichijodani Asakura Family Site Museum](https://asakura-museum.pref.fukui.lg.jp/theme/ver2022/voiceguide/en.html)
- Castle foundations and approach stonework. [Shiga Prefecture's Azuchi Castle guide](https://www.pref.shiga.lg.jp/sd00/2516.html)
- Timber framing and early castle details. [Ministry of Land, Infrastructure, Transport and Tourism's Inuyama Castle guide](https://www.mlit.go.jp/tagengo-db/common/001561398.pdf)
- Plaster roofs and defensive details from the early 1600s. [UNESCO's Himeji-jo listing](https://whc.unesco.org/en/list/661/)
- Interior finishes and display furniture. [The Met's shoin room](https://www.metmuseum.org/art/collection/search/640986), [Kyoto National Museum's sixteenth-century lacquer chest](https://www.kyohaku.go.jp/eng/collection/meihin/urusi/item06/)

### Dragon mountain inn

M380 and M381 use a warm cypress, slate, clay and celadon palette. Keep grain subtle and use the silhouette, joinery and material edges to distinguish pieces from normal gameplay distance. Use separate meshes for the door leaf and frame. Place the frame from the actual two-block doorway cut, place the stoop from the grade below it, and drive the leaf from the existing portal. Build shelves with open compartments and leave enough space around jars for their outlines to read. Test the approach and return from the inn, then inspect the prop at gameplay distance and in a close daylight capture. The other Dragon mountain maps remain in the test build.

### Autumn Unicorn route candidate

`rebuild_unicorn_route.py --profile <isolated-profile>` stages M387, M389, M390,
M392, M395 and M396 without editing the live index or mapdata. M875 receives the
same textured-tree substitution. The screenshot with dark rectangular patches
is **M390**: those patches are the authored burned fields, not missing houses.
The three actual shacks had been replaced with open market canopies; the candidate
reuses fitted `cakon_hamlet_hut` models with invisible footprint collision.
Existing `iuchi_diorama_autumn_maple` trees replace the voxel maples, retaining
their positions and sway. New map-local ground overlays blend broad earth paths,
autumn meadow and organic burn scars; the cottage veranda remains exposed.
Existing Japanese wells, benches, planters and flowers dress the clear frontage.

Validate with `test_rebuild_unicorn_route.py`, `check_unicorn_route.py <profile>`,
and the existing `autumn-inn`, `hafuna` and `yotomo-cave` route checks. Candidate
assets, reviewed images, selected base/candidate rows and the M390 hashes are in
`_art\preview\unicorn-route`. Do not copy the entire candidate index over concurrent
work: merge only its selected rows after verifying the recorded bases and arranging
a safe live cutover. This rebuild is now **installed in the live worktree**. The existing
yurt model has not been identified; open pavilions are not labelled as yurts.

### Cakon alley street candidate

`rebuild_cakon_street.py --profile <isolated-profile>` replaces only the two
oversized M417 wall prisms with twelve recessed timber machiya façades. Curved
tiled roofs, lattice shopfronts, balconies, planters, a well and benches replace
the blank wall without adding electrical poles or wires. The first house
footprint starts beyond the original follower anchor at (28, 6). The original
ambush events, river gate, gate requirements and animations are unchanged;
closed decorative house doors do not invent new interiors.

Run `test_rebuild_cakon_street.py` and `check_cakon_street.py <profile>`.
The latter captures the unchanged gameplay camera at two street positions;
only the render-quality hint changes to permit full-resolution screenshots.
Run the existing `cakon-gate-locked`, `cakon-gate-no-bypass`, `cakon-gate-east`,
`cakon-gate-west`, `cakon-market-alley` and `cakon-alley-market` route checks
against the same isolated profile. Candidate assets, selected rows, receipts
and normal-camera proof images are in `_art\preview\cakon-street`.

Both rebuilds are now **installed in the live worktree**, without a commit or
push. `publish_unicorn_cakon.py --apply` performed the coordinator-authorized,
one-shot guarded cutover: source and map hashes, all selected base rows and every
candidate/reused asset hash were checked under exclusive critical-file handles.
All 328 unrelated index rows and ten reused textures were preserved; no packs
were modified and no loose assets were removed. The exact installed paths and
hashes are recorded in `_art\preview\unicorn-route\live-cutover.json`.

The publication merged only
M387, M389, M390, M392, M395, M396, M875 and M417 in
`_tools\rpgcobo-tool\project\resource\native_environment\index.json`,
copying their generated native assets to that directory, and publishing only
`_tools\rpgcobo-tool\project\data\mapdata\M390.bw` and `M417.bw`.
Persist the matching `rebuild_unicorn_route` and `rebuild_cakon_street` patches
in `tools\gen_maps.py`; do not overwrite it with a stale whole-source snapshot.
Check selected base rows, source hashes, map hashes and reused texture hashes
before publication; arrange the live tester's cutover and final resource-pack
build with the coordinator. The per-candidate `cutover-manifest.json` files
enumerate exact staged assets and their live destinations. The old publication
manifests are intentionally rejected after installation rather than overwriting
a later change. The focused tests use captured pre-rebuild row fixtures and
remove only their own installed generator hook in memory, so they remain usable
both before and after publication.

Post-install verification used the actual live bytes copied into the isolated
profile: eight focused regressions, seven Unicorn journeys, three closed-hut
collision checks, six Cakon gate/travel checks and the Welcome Road inn, Hafuna
testimony and Yotomo cave round trips all passed. Both unchanged-gameplay-camera
Cakon captures show the party unobscured. Proofs and native logs are in
`_art\preview\cakon-street\live-verification`; the live tester was not interrupted.
