# v172 new-map fixes (provenance)

Scripts that produced the v172 corrections to the maps added in v171. They were
run against an exact v171 install; the absolute paths at the top of each script
point at that local staging and must be adjusted before reuse.

- `make_fix.py`: M653 Phoenix trial path. Adds M297 #17# page 2 (trial lead-in
  for saves with G701 and without G1731), keeps the 246 objective (G1230),
  limits M653 #16#'s 247 objective to 246, or to 211 while Haruki leads, and
  adds the M297 trial beat to `RokuganMarkerData.sk`. It also restores
  `resource/trial/phoenix_trial.json` and the two `trial_lantern_*.png`
  sprites, without which `RokuganTrial.sk` cannot start the trial.
- `edge_variant.py`, `build_isawa.py`, `extract-list.txt`: M795/M796 (Isawa
  mountain path and shadow ridge). They add an organic snow-to-trail floor atlas
  and a continuous rock toe in place of square tile outlines while keeping the
  stair treads, events, heights and route collision. They depend on the
  isawa-mountain stage sources (`stage.py`, `phoenix-overland/refine_isawa_ridges.py`,
  `fever-overland/sculpt_ridge.py`) and the M795/M796 definitions in `tools/gen_maps.py`.
  The changed scenery shipped in pack generation `v0bd562458069792248eb6165`,
  built with `rt_packs.py build --previous vf0036660d119da9f25b9843b --overlay`.
- `isawa_edge_rows.json`: the resulting M795/M796 rows in
  `resource/native_environment/index.json`.
- `make_candidate.py`: merges those rows into `index.json`. For M180 (Salt Cedar
  Cut), it moves cedar and matsu placements that sat between the camera and the
  road (from 22 cells on the camera side to 2 cells past the road) to open
  ground away from the route. A tree that has no free spot is removed. Ground,
  barriers and events are unchanged.
