# Scene color review

I reviewed 66 installed scenery captures and grouped the places with the strongest need for more color. The candidates use map-local descriptor aliases, so a material shared elsewhere keeps its original art.

| Area | Scoped maps | Color direction |
| --- | ---: | --- |
| Shadowlands march, Shifting Waste, and Shiro Hiruma | 21 | Cool slate and deep plum around dried wine-red taint and ochre route cues. The brightest notes stay on terrain that tells the player something. |
| Shiro Iuchi tower, siege camp, wind tunnel, and jade mines | 17 | Amber wood against indigo and plum, yellow bronze details, clear emerald seams, and a forest-green Dragon camp canvas. |
| Buried Leaves, the Soshi camp and hall, and Yotomo | 5 | Scorpion crimson in brocade and lacquer, stronger reddish canvas and indigo awnings, and autumn warmth against violet roof tiles. |

## Preview and install

Start in the existing Coast Road scratch folder with an idle isolated RPG-Cobo slot. Set the two local paths before running the following commands.

```powershell
$py = 'C:/AI/comfy-3d/venv/Scripts/python.exe'
$repo = 'C:/Users/akodo/.copilot/repos/copilot-worktrees/Traveler/akodoreign-laughing-chainsaw'
$slot = 'C:/Users/akodo/Documents/Codex/2026-11-20/ok/work/multi-window/profiles/slot-a'
& $py color-audit/scene_palette.py stage $repo color-audit/bundle-dried --profile $slot
foreach ($map in 'M458','M465','M408','M412','M394','M396') {
    & $py run_preview.py $repo $map --profile $slot --daylight
    if ($LASTEXITCODE -ne 0) { break }
}
```

After the native preview, use the same recipe with `publish`. It compares the profile's palette rows, resource payloads, collision maps, and story against the review receipt before merging only the reviewed rows into the live index. The new descriptors and textures use a `_story_palette` suffix and load the original models. The original texture remains available for every map outside this set.

The optional `prepare` command rebuilds resources from the live baseline before publication. To isolate a group for additional review, pass `--groups shadowlands`, `--groups iuchi`, or `--groups autumn` to `prepare` and choose a separate bundle directory.

The offline profile verified all 43 story and world pairs, 53 unchanged mesh references, and 42 texture dimensions and alpha planes. The geometry, event data, instance transforms, portcullis, water, light, and animation parameters stay in place. `material-review.jpg` shows the revised material swatches. Initial native daylight review approved Iuchi and the Soshi hall. The revised Shadowlands floor avoids pastel pink by deepening the plum and taint colors and adding seamless mottling. The ochre route material and all other textures match the previewed bundle. See `dried-material-review.jpg` for the two revised swatches.


## Vivid pass (2026-12-12)

`washout_audit.py` measures every index row: the area-weighted effective colour (texture mean x basecol x vertex colour) of each material, flagged grey, pastel or dull by HSV. The main cause was `ambient_buildings.py`, which stamped the raw ambientCG scans over clan textures. As a result, every castle's timber was the same grey-brown (89,79,70) and every plaster was grey-white. `build_clan_castles.py` skipped its clan colours for those finishes.

`vivid_pass.py` stains 42 shared textures to deep targets: Doji blue, Akodo gold, Isawa indigo granite with vermilion timber, Kitsuki jade, Kaiu cedar and Crab slate, Cakon amber timber, slate setts and umber silt, Kamen amber and red lacquer, volcanic umber ash, Hiruma indigo slate and buff quarry stone. It keeps each scan's pattern about its median and refuses textures used outside their cleared maps. The previous bytes and the receipt are in `vivid-undo/`, and `vivid_pass.py undo` reverts the pass. Both builders call `vivid_pass.stain`, so a rerun keeps the colour. Kyuden Hida is unchanged because it is the reference. Before and after captures are in `_art/preview/vivid-pass/`.
