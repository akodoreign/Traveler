# Scene hand fitting

Run `python -B tools/scene_arms.py --report arm-check.json` at the repository root to inspect the active pack. Each N or F row lists maximum wrist angle in degrees, frames over 65 degrees and the frame with the largest bend. A large angle calls for inspection. Six nonstandard rigs have no matching pair of human arms.

To stage a build, pass `--output <new-folder>`. The tool reads only the active pack and writes an overlay under resource/native_environment. Rebuild and verify the packs with rt_packs before shipping. Run `python -B -m unittest test_scene_arms` from tools after packing. Repeating the scan of a fitted release should produce zero changes.

## Adding a scene

1. Trace the prop transform and actor scale in the scene script. Use a dedicated generator for cylinders, flat surfaces or a moving contact. The fan and spear use quest_grip.handle. The kettle shows a handle perpendicular to the actor. The Go board uses the fingertips as the contact point.
2. Register a generator in REBUILD or GUIDES for a fresh solve. For ordinary clips the arm pass swivels the elbow with the wrist and palm fixed. Register a pad only when the generator supplies that exact offset. Check both arms after serialization.
3. Review the proposed hashes alongside the original and new gameplay frames. Merge only reviewed source/result pairs into scene_arm_sources.json. This prevents a second pass on previously fitted data. A changed source requires review before replacement. Keep the existing scene and skeleton timing.
4. Test the actual interaction, its release and any interruption. Use the game logs and screens to verify the correct character, prop and equipment. Numerical contact tests cannot detect every sleeve, hand or prop collision.
