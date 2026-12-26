@echo off
rem Builds the C++ model tools into tools\cpp\bin (Visual Studio Build Tools 2022).
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>nul
cd /d "%~dp0"
if not exist bin mkdir bin
cl /nologo /std:c++20 /O2 /EHsc /fp:fast /arch:AVX2 /W3 neck_builder.cpp socket_envelope.cpp /Fobin\ /Fe:bin\neck_builder.exe || exit /b 1
cl /nologo /std:c++20 /O2 /EHsc /fp:fast /arch:AVX2 /W3 neck_skin.cpp socket_envelope.cpp /Fobin\ /Fe:bin\neck_skin.exe || exit /b 1
cl /nologo /DUJI_PLATES /std:c++20 /O2 /EHsc /fp:fast /arch:AVX2 /W3 smith.cpp /Fobin\smith_uji.obj /Fe:bin\smith_uji.exe || exit /b 1
for %%T in (hiruma_weave socket_check uji_head uji_armor judge_fit tidal_shore coffer human_remaster clan_dye fabric crests skin_match world_remaster motion_remaster effect_forge garment_fit hand_forge grip_motion body_trim cloth_motion weapon_forge model_view loom weave smith wear_forge trinket_forge creature_forge creature_tie svg_forge photo_arms photo_crests face_forge ink_scale portrait_frame surface_forge map_colours nature_forge house_forge water_forge rock_weather market_gate coastal_finish) do cl /nologo /std:c++20 /O2 /EHsc /fp:fast /arch:AVX2 /W3 %%T.cpp /Fobin\ /Fe:bin\%%T.exe || exit /b 1
