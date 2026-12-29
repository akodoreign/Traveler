@echo off
setlocal
rem Run in the x64 Native Tools prompt with the path to Kits\FidelityFX.
if not exist "%~1\upscalers\include\ffx_upscale.h" exit /b 2
cl /nologo /std:c++17 /EHsc /LD /O2 /MT /guard:cf /I"%~1" traveler_fsr.cpp amd_gpu.cpp /link /DYNAMICBASE /NXCOMPAT /guard:cf /out:traveler_fsr.dll d3d12.lib dxgi.lib bcrypt.lib d3dcompiler.lib opengl32.lib
exit /b %errorlevel%
