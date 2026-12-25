@echo off
rem Builds the C++ model tools into tools\cpp\bin (Visual Studio Build Tools 2022).
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>nul
cd /d "%~dp0"
if not exist bin mkdir bin
for %%T in (tidal_shore coffer human_remaster clan_dye fabric crests skin_match world_remaster motion_remaster effect_forge garment_fit hand_forge grip_motion body_trim cloth_motion weapon_forge model_view loom weave smith wear_forge trinket_forge creature_forge creature_tie svg_forge photo_arms photo_crests face_forge ink_scale portrait_frame surface_forge map_colours nature_forge house_forge) do cl /nologo /std:c++20 /O2 /EHsc /fp:fast /arch:AVX2 /W3 %%T.cpp /Fobin\ /Fe:bin\%%T.exe || exit /b 1
