# Traveler route style

The user asked for the graphics and style of every traveler path to be homogenized, using the best routes as the
standard (2026-12-12). The references are the Crab route (Kyuden Hida town, Maw gate, Hida village and cellars),
the Tortoise Cove tide cave (`M318`), and the coastline caves (Yasuki sea cave and smugglers' cave, `M470`/`M480`/`M481`,
and the Doji tide cave).

## What the reference routes share

- **Deep, rich colour.** Mid-to-dark, saturated values in one coherent palette per region. This includes Hida's navy
  kawara and turf (67,110,42), Isawa's indigo granite and Yasuki's clear aqua shallows. Never neon or washed out. See
  the user's standing rules on vibrant colour and deep clan dyes.
- **Clean materials.** Scans are normalised about their median at low contrast, so relief reads without changing the
  colour. Stone uses a normal map.
- **Smooth transitions.** Sand runs into turf and rock runs into floor, with no squares the size of a cell.
- **Depth and grounding.** The feet of cliffs and walls are darker, buildings and trees sit in their own shade, and
  the rock reads as shaped rock rather than flat walls.

## What was wrong with the other routes

`scorpion-rework/voxel_to_parts.py` converted 139 maps for the Scorpion, Unicorn, autumn valley, Dragon, Kamen,
volcano and castle districts to `mNNN_scorp2_ground`. Each tile family got its own material, so grass, dirt and road
met in hard half-metre squares. Tints were neon, there was no shading, and the long backdrop cliffs were plain boxes.

## The route-style ground (`route_ground.py`, `rs1`)

`route_ground.py` rebuilds only the ground mesh of those rows. The geometry and the `.bw` collision stay the same.
Buildings, props, lights, water and gates in the row are unchanged.

- **Colour field.** Each map gets a regional palette (`REGION`), blurred to about 0.7 m transitions and weathered.
  The field carries turf drifts, standing water in marshes, cliff-foot occlusion, and contact shade around building
  footprints and under trees. The field is written to the vertex colour stream: SMDL role 2 (`SK_COLOR1`), four
  normalised ubytes, multiplied in `pbr.basic`.
- **Shared detail textures.** Five grey, median-normalised 512 px textures provide the surface pattern: `rs1_detail_*`
  for meadow, earth, rock with a normal map, snow, and paving with a normal map. The vertex colour equals the target
  colour divided by the texture mean. Soft tops have welded normals and colours.
- **Towns.** Maps with a castle, town, city, village or market name, or four or more buildings, keep a dressed stone
  road (paving) instead of an earth track.
- **Backdrop cliffs.** A large free-standing rock fill is sculpted into the box. The relief has layered strata,
  darker crevices, a rounded shoulder and a turf lip. Existing Comfy buttress rocks (`scorp2_r_*`) are set into the
  foot of the cliff, and regional trees line its top. The added placements are stored in `rows/<MID>.added.json`,
  so a rebuild replaces exactly those placements.
- **Unicorn-route overlays.** The six baked overlay placements (`*_unicorn_route_v1_ground`, `M387`–`M396`) are
  replaced. Their story surfaces are carried over in `MAP_COLOUR`: the M390 burned fields and the M392 salted fields.

```powershell
$py = 'C:/AI/comfy-3d/venv/Scripts/python.exe'
& $py -E route_ground.py M390 M347       # build and install these rows
& $py -E route_ground.py --all           # every row still on scorp2 or rs1 ground
& $py -E route_ground.py M390 --stage-only
& $py -E capture.py rs1 --all --sheet sweep.jpg   # native gameplay-camera captures
```

Each install writes `receipts/install-*.json` containing the previous terrain names, the dropped overlay placements,
and the file hashes. To revert a map, put its previous `terrain` back and remove the placements listed in
`rows/<MID>.added.json`. The old `mNNN_scorp2_ground` assets are kept.

## Clan towns (`route_buildings.py`)

The user wants buildings like the Crab buildings, themed for each clan (2026-12-12). Kyuden Hida's town draws the
map's own building volumes with `world_mesh` in one palette of scanned finishes: masonry, dark cedar, plaster, shoji,
kawara, deck boards and a lacquer accent. Its kawara roofs are fitted with courses, eaves, rafters and ridge caps,
along with porch posts and rails (`fitting_strip`). It adds porch cloths at the doors and fitted door leaves
(`find_facades`).

`route_buildings.py` applies the same recipe to the 62 converted maps that had generic Comfy houses (`scorp2_b_*`
and the large keep pieces). The finishes are `castle_rs1_<region>_*`:

| Region | Roof | Wood | Accent | Porch cloth mon |
| --- | --- | --- | --- | --- |
| Scorpion | oxblood | black lacquer | gold | curled tail |
| Kamen | plum | lacquer | gold | mask |
| Autumn valley | violet | warm cedar | crimson | leaf |
| Unicorn | royal purple | pale plaster | white and gold | crescent |
| Dragon | jade | indigo stone | gold | three commas |
| Volcano | dark jade | basalt | ember | three commas |

All mon are original designs. The building shells match the collision exactly, and the door leaves follow the real
portals. Each map's additions, the removed houses and the previous doors are in `rows/<MID>.town.json`. Receipts
are in `receipts/town-*.json`.

## Castle districts, step faces and Bayushi's Labyrinth

- **Roofless halls.** The 11 × 6 m lacquer hall blocks in the Kyuden Bayushi districts had no 3D piece and showed as
  black boxes. They now have plaster walls between their posts under a fitted clan kawara roof (`hall_blocks`). Keep
  floors (`1F`–`4F`) are excluded.
- **Stone floors.** Castle courtyard roads are stone tiles, so walkable stone tops use the paving treatment rather
  than the dark masonry finish.
- **Step faces.** Vertical rock faces of height steps are subdivided with inward strata relief and layered colour.
  The relief tapers to nothing at feet, lips and exposed corners, so nothing cracks open (`sculpt_faces`).
- **Hedge maze (M581–M586).** The hedges are clipped boxwood: an original generated leaf texture with a normal map
  (`hedge_texture.py`), sunlit tops, leafy swelling sides and a darker foot (`sculpt_hedges`). The old courtyard
  props left in the corridors (trees, lanterns, tables, mask stands) are removed and recorded in
  `rows/<MID>.strays.json`.
- **Corridor walls.** Four shoji screens from the old training court cut maze corridors on M581–M583. `gen_maps.py`
  `labyrinth_yard` now removes free-standing low plaster and shoji pieces in maze cells that are not part of a hall,
  the keep frame or a shrine, and plants the hedge line through. The maze layout and every event are unchanged,
  checked against `map.json`. Only the three `.bw` worlds were recompiled; the previous ones are in
  `receipts/bw-before/`. The native test player walked through the former screen line on M581.

## Unicorn path and castle districts

- **Castle districts.** The user said the purple Comfy castle "looked like blurred shit" (2026-12-12). In the
  outdoor `Shiro`/`Kyuden` districts, roofless halls are now built Crab-style by `crab_hall`: a dressed stone
  plinth, dark posts and beams over the plaster, and fitted kawara. Footprints of keep size get one or two set-back
  storeys with shoji under their own roofs. Keep floors, towers, stairs and rooms are left as they were.
- **Yotomo dovecotes.** The dovecotes on M374 and M396 were 4 × 2.5 m huts. They are now Crab-scale: 5–6 m
  footprints and two-storey lofts. This was changed in `gen_maps.py`, and both `.bw` worlds were recompiled (the
  previous ones are in `receipts/bw-before/`). Ten auto-placed townsfolk move clear of the larger buildings. Only
  their `pos` fields were patched in `map.json`; the earlier file is in `receipts/map.json.before-dovecotes`.
- **Garden stones.** The flat white `scorp2_m_togashi_garden_stone` pieces read as sunken hulls. They were swapped
  for Hida's `castle_tamori_stones` (56 placements on 9 maps, `prop_swap.py`, receipt in `receipts/swap-*.json`).
- **Unicorn stone.** The masonry is deepened from pale grey to purple slate (72,62,98).
- **Keep floors.** The conversion had placed a ×5.8 Comfy pagoda inside the Iuchi and Togashi keep floor rooms
  (M531–M534, M624–M627). It is removed. The rooms' own walls are drawn in the clan finishes, with no roof.
- **Paved courts.** In towns and castle yards, stone laid flat at ground level (cliff-family tiles) is paving.
  Before this, the Togashi crosses took the indigo rock colour. Dragon paving is warm dressed stone (142,130,114) and
  Dragon earth is warm loam (112,86,64) rather than grey.

## Lion lands (`lion_route.py`)

36 Lion-path maps had never had a native environment pass and drew raw engine voxels: Hiruto's castle town,
castle, towers and rooms; Goroso's castle; Shiro Akodo with its dojos and halls; the Lion roads and the ford camp;
and their shops and inns. The user asked for them to be remade and homogenized, including the castle gate and
yard (2026-12-12).

Each map goes through four steps:

1. `voxel_to_parts.convert` with the clan set to `lion`.
2. A check that every placed model exists. A missing model crashes the map, so each one is remapped to its
   converted copy or dropped (`receipts/lion-missing-models.json`).
3. `route_ground` with the Lion palette: golden plains turf, ochre roads and sandstone.
4. `route_buildings` with the Lion theme: bronze kawara, dark cedar, gold and an original sun-mane mon.

Castle gates get Hida's granite gatehouse recoloured in Lion sandstone (`scorp2_lion_gatehouse`). Castle yards are
recognised by name; the interior registry (`INTERIORS`/`ROOM_OFS`) keeps halls and rooms from being roofed. Sculpted
backdrop cliffs and their tree lines are never applied indoors.

On M242, Lord Hiruto's hall had both the Lion and the Phoenix chapter portals stacked on one doorway. The user asked
to spread them, so the hall now has a second doorway in its shoji bay (`gen_maps.py`, `.bw` recompiled, one event
position patched). Both paths walked into the hall in the game.

## The remaining raw-voxel maps (`homogenize_route.py`)

The user asked for every map that was not yet homogenized to get the same treatment (2026-12-12).
`homogenize_route.py --find` compares `data/map.json` with the index and writes `homogenize-candidates.json`
(map, name, traveler path, region, why, action). 118 maps on the traveler paths, their towns, shops and inns were
converted with the Lion recipe (convert, `fix_missing`, `route_ground`, `route_buildings`, gatehouses). Six regions
are new:

| Region | Maps | Roof | Accent | Mon |
| --- | --- | --- | --- | --- |
| Crane | Garden Under Shadow, Kyuden Doji, the Crane port and coast, Pleasant Eaves, the islets | blue-black | silver | crane in flight |
| Phoenix | the shrine road, Shiro no Kamatori, Zumiki, Honored Treaty City, the coast temple town | vermilion | gold | flame feathers |
| Mantis | the Isle of Silk, Tortoise Island, the Mantis council | deep green | gold | crossed forelegs |
| Crab | Yasuki Yashiki, Hoshi-no-Ichi's ward inn | Hida navy | red lacquer | shell and claws |
| Imperial | Otosan Uchi (the year 400), Shiro Izumida | gold-bronze | vermilion | chrysanthemum |
| Ronin | Cakon, the eta village and quarter, Floating Flowers, the Wounded Lion, the Oracle's town | slate | vermilion | river arcs |

Left alone: engine templates, the empty gen_maps stubs (Kyuden Hida floors, Kyuden Doji rooms and others whose
content moved to the clan castles), the island towns Codex is rebuilding (M223, M225, M750-M752), the Isawa court
(M653) and the battle backdrops (M8xx, lowest priority).

- **Castle gates at street level.** On M228 and M210 the castle gate stood on the 6 m wall top with no way up, and
  M210's armoury half covered it (user: "no walkway to castle door here and blocked by house"). `gen_maps.py` now
  cuts both gates into the wall face at street level (M210's moved east), `homogenize_gates.py` recompiled only those
  worlds and patched the changed event positions, and the test player walked both from the street into the castle.
- **Gate approaches.** Cliff dressing skips 3.5 m either side of a portal and 7 m in front of it, and
  `clear_gate_approaches` removes converter rocks and trees from every portal and gatehouse approach
  (`rows/<MID>.gateclear.json`).
- **Floating caps.** A ridge cap left over a dark-wood stall that the conversion replaced with a Comfy piece is not
  drawn (`route_buildings.stray_caps`).
- **M216 ridge.** The coast road's backdrop hill alternated heights every column and drew a comb; it is now a
  rolling ridge (`.bw` recompiled).

Receipts: `receipts/homogenize-*.json`, `receipts/homogenize-gates/` (gen_maps, map.json and `.bw` before-images).

## Rules for later passes

1. Take colours from the regional palette and keep them deep and saturated. If a material reads grey or pastel in
   the game's warm haze, push its saturation; do not lighten it.
2. Normalise scans about their median, at a contrast of about 0.1–0.3. Give stone and rock a normal map.
3. Do not let one surface meet another in a cell-sized step. Blend colour through vertex colour or a baked field.
4. Darken the feet of cliffs, walls and buildings. Shade under trees.
5. Sculpt rock and dress it with Comfy rock and trees. Never leave a long box wall.
