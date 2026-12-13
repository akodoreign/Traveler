# Rokugan Traveler: Unreal Engine 5 remake

This branch (`unreal-remake`) holds the Unreal Engine rebuild of Rokugan Traveler. It's an orphan branch that shares
no files with `main`, where the RPG-Cobo game lives. It's a full remake: systems, levels, content and dialogue are built natively
in Unreal, with the RPG-Cobo game as the design reference only. Nothing from `main` is loaded at runtime.

## Layout

| Path | What |
|---|---|
| `RokuganTraveler/` | The Unreal project (C++). Open `RokuganTraveler.uproject`. |
| `tools/export_easy.py` | Copies reusable art and audio out of a `main` checkout for import into Unreal. |
| `tools/run_tests.ps1` | Builds the project and runs the automation tests headless. |
| `docs/REMAKE-PLAN.md` | The remake plan, ground rules (including the dialogue rebuild and exposition pass) and current status. |

## Requirements

- Unreal Engine 5.9 (Epic Games Launcher)
- Visual Studio 2022 Build Tools with the C++ workload, the Windows SDK and the .NET Framework 4.8 SDK
- VS Code as the code editor (the project is set to open code in it)

## Exporting assets from the RPG-Cobo game

Run from a checkout of `main`, writing to scratch space outside the repo:

    python -E tools/export_easy.py <path-to-main-checkout> E:/TravelerUnreal/export

It copies the game database JSON, music and sound, 2D art (portraits, enemy sprites, effects, icons) and the
`.glb` 3D models, and writes `manifest.json` with each file's source and checksum. It's safe to re-run: only
changed files are copied. Map layouts and the RPG-Cobo `.mdl` models aren't exported yet.
