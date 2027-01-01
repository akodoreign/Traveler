# CastRig portrait colors

The source sheets here target the fitted CastRig heads. Every look uses its own eye, skin and strand artwork. The material outputs are standard sRGB PNGs. Keep the native skin tint, white eye and hair multipliers, original normal maps, alpha, socket, rig, expression channels and unrelated wardrobe textures. The game needs no SVG support.

## Repeat a bake

Run from the project root. The reference build used Python 3.15, Pillow 13.0, NumPy 2.5.5 and resvg-py 0.6.0. OpenCV is needed only for the projected eye proofs. The rig path can be set with `--rig`. The examples use PowerShell.

```powershell
$kit = 'tools/cpp/portrait_kit/castrig_svg'
$local = '.git/traveler-local/next514'
$cast = 'E:/TravelerStage/results/PhotoHuman-Gendo-0101/CastNext/CastRig'
python -B "$kit/studio.py" 100
python -B "$kit/studio.py"
python -B "$kit/verify.py"
python -B "$kit/sealed.py" --native "$local/hires" --out "$local/makeup/next" H002
python -B "$kit/verify.py" --rig $cast --native "$local/hires" --out "$local/makeup/next"
python -B "$kit/verify.py" --rig $cast --native "$local/hires/incremental" --out "$local/makeup/incremental"
```

An unmodified first bake requires the GLBs, the original packed hair charts and native staging inputs. The default output directory is `$local/makeup`. The initial 48 sealed contract fits use `makeup/next`. H062 through H072 use `makeup/incremental`. Each contains a `sources` folder with original hair PNGs. Keep these snapshots with the private rig inputs. For a fresh output folder, use `--original-hair PATH` to select the corresponding original snapshots. If the live pack already contains recolored hair, the source hash check refuses a second pass.

The source skin and cornea come directly from the original GLBs. Stage the fitted native meshes and unmodified donor charts in the `--native` directory before comparison. The nine companions and additional contract looks that carry secondary iris coordinates preserve their iris color on the complete UV0 cornea chart. The native importer must select UV0 for both normals and color. Skin artwork uses verified eyelid, cheek and mouth landmarks. P132 has its own tattoo layout. His current bare head has no hair slot. The P100 check rejects changes through the bridge scar.

Each output directory contains per-person metadata, before and after texture crops, and a `resource/native_human/tex` directory. The verification run compares every face and eye UV to every native variant, checks texture bindings, matches source SVG and result digests, and tests iris and sclera brightness. Its `checks.json` values are mean sRGB code values in the pupil, iris and sclera, in that order. These texture proofs do not simulate game lighting.

To create a new design use `--author` with explicit IDs. This regenerates the selected SVG sources and will replace local artwork. Preserve hand edits first. The regular bake uses the existing SVG files. For new contract or NPC fits, `sealed.py` verifies the archive entry against its QA record and CastRig hash. It samples the active iris and strand colors and allocates artwork by role and fit ID. Use `--record` with the verification script to add reviewed output hashes after a deliberate change.

## Corneal projection and Mitsue

```powershell
python -B "$kit/daylight.py" --author
python -B "$kit/daylight.py" --author --out "$local/makeup/daylight24" --pupil 24 P100
python -B "$kit/garnet.py"
python -B "$kit/proofs.py"
```

The isolated `daylight` variant places concentric circles in the frontal eye plane and samples them through the measured radial mapping of each cornea onto UV0. The corresponding `sheets` folder has two SVGs per fit. The usual pupil diameter is 32–44% of the iris diameter. `daylight24` is a separate bright-light test. `garnet` contains P105’s dark garnet eyes and softer liner. Its native eyes and skin take priority over the neutral P105 copies when using that design. Keep her original strand pass. The eye swatches are frontal projections without lids or game lighting. Reflections are baked into the maps and move with the gaze.

For any approved combination, use one finished PNG per matching material. Never overlay two finished color maps. None of the scripts install a game pack.
