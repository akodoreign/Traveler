@echo off
rem Builds the C++ model tools into tools\cpp\bin (Visual Studio Build Tools 2022).
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>nul
cd /d "%~dp0"
if not exist bin mkdir bin
cl /nologo /std:c++20 /O2 /EHsc /fp:fast /arch:AVX2 /W3 human_remaster.cpp /Fobin\ /Fe:bin\human_remaster.exe || exit /b 1
cl /nologo /std:c++20 /O2 /EHsc /fp:fast /arch:AVX2 /W3 clan_dye.cpp /Fobin\ /Fe:bin\clan_dye.exe
