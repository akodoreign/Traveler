# Rokugan Traveler: Unreal Engine 5 remake

This branch (`unreal-remake`) holds the Unreal Engine rebuild of Rokugan Traveler. It's an orphan branch that shares
no files with `main`, where the RPG-Cobo game lives. It's a full remake: systems, levels, content and dialogue are built natively
in Unreal, with the RPG-Cobo game as the design reference only. Nothing from `main` is loaded at runtime.

## Layout

| Path | What |
|---|---|
| `RokuganTraveler/` | The Unreal project (C++). Open `RokuganTraveler.uproject`. |
| `tools/run_tests.ps1` | Builds the project and runs the automation tests headless. |
| `docs/REMAKE-PLAN.md` | The remake plan, ground rules (including the dialogue rebuild and exposition pass) and current status. |

## Requirements

- Unreal Engine 5.9 (Epic Games Launcher)
- Visual Studio 2022 Build Tools with the C++ workload, the Windows SDK and the .NET Framework 4.8 SDK
- VS Code as the code editor (the project is set to open code in it)

## Main is inspiration only

Nothing is copied from the RPG-Cobo game on `main`: no art, audio, data or dialogue lines. `tools/dump_dialogue.py`
prints a map's original dialogue as reading material for writing the new scenes; it writes nothing into the project.
