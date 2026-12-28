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
