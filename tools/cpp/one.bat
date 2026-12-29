@echo off
rem Builds a single C++ tool:  one.bat NAME
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat" >nul 2>nul
cd /d "%~dp0"
cl /nologo /std:c++20 /O2 /EHsc /fp:fast /arch:AVX2 /W3 %1.cpp /Fobin\ /Fe:bin\%1.exe
