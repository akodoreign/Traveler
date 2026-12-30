# Traveler portrait builds

Use the x64 Visual Studio 2022 developer prompt on an AVX2 machine with Python 3.11 or later. Run this command in this directory, substituting your input directories and a new, empty output path.

    python rebuild.py --carriers C:\Kit\build --portraits C:\Kit\build\portraits --out C:\Kit\check449 --compare

For one character add `--name mitsue`. The private source portraits and neutral rig inputs are identified by hash in expected.json. The release contains the fitted game assets. This developer check ends before fitting.

## Change a portrait

Use cpp/RokuganCharacterKit.h for the shared parameters. cpp/direct_targets.h maps game names to presets and retains Tamotsu's approved profile. cpp/identity.h evaluates the facial surfaces, lids and character details. The separate male and female headers still supply skin and hair attributes. The runtime uses the generated models and maps. Inclusion of a helper in the header alone does not enable it in the game.

Build from shared_female.mdl or shared_male.mdl and the matching 1024 by 1536 front portrait. Never use a previous fitted head or sculpt as a starting surface. For an intentional change omit --compare, inspect the two raw builds and review the new hashes before updating the baseline. Compare on the same compiler and hardware. A matching hash tests repeatability, not likeness.

## Check before release

Review the front, three-quarter, profile and untextured profile views. Compare against the front portrait at matched eye spacing. Inspect the scalp, ears, lower eyelid, lip seam, jaw underside and neck. Check the hat version separately.

Run the character workshop's collar and accessory fitting stage on the fresh output. Check normalized skin weights, exposed neck folds and outfit clearances. Verify both normal and equipped in-game actors before publishing. The raw generator output must never be copied over the fitted game resources.

## Installed heads

The Traveler heads in the packs went through one more stage after this kit. Each was reshaped to match its portrait and a TRELLIS.2 reconstruction, measured from every side. Points, triangles and bones keep their order, so the rig, expressions and gear still fit. Rensei also has fringe locks added after his last point. rebuild.py reproduces the raw builds only. Installing one of those over a Traveler undoes this work.

Three things hang on the face shape and have to follow it: the expression file, the fitted headgear (native_tailoring) and the bare-neck head (_ring), whose neck may only be drawn in below the points an expression moves.

Judge a head in the running game, not from its file. The game scales the head with the body (proportions in resource/native_chara/roster.json). Natsuko is drawn 12% taller than wide, so her installed head is shorter from brow to chin than her portrait, and matches it on screen. The other seven are not corrected for their scale.

Natsuko's skin is not a plain kit bake. The kit draws her scar three times (the bridge scar in cpp/identity.h, the scar marks in cpp/skin.h and the detail copied from the photo), which shows as a doubled line. Her installed maps start from a bake without any of them, and the scar is painted once along the path measured on her portrait. decals/atlas.json records that map as her base, so decals/bake.py refuses a plain kit bake for her.
