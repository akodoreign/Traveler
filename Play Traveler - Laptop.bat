@echo off
setlocal
title Traveler - Laptop startup
pushd "%~dp0_tools\rpgcobo-tool" 2>nul
if errorlevel 1 (
    echo Extract the full game and place this file beside Play Rokugan Traveler.bat.
    pause
    exit /b 1
)
set "log=..\..\Traveler-startup.txt"
> "%log%" echo Traveler laptop startup
if errorlevel 1 (
    echo Cannot create the startup log. Extract the game to a writable folder.
    popd
    pause
    exit /b 1
)
ver >> "%log%"
for %%F in (rpgcobo.exe sakanagl.dll boot.sk project\sakana.proj project\ClientConfig.sk project\testplay.sk project\rtpacks\active.json) do (
    if not exist "%%F" (
        echo Missing %%F. Extract the full Traveler ZIP again.
        >> "%log%" echo Missing %%F
        popd
        pause
        exit /b 1
    )
)
echo Starting Traveler in a small window with low graphics.
echo If the game closes, see Traveler-startup.txt in the game folder.
".\rpgcobo.exe" -testplay -rt-laptop >> "%log%" 2>&1
set "result=%errorlevel%"
>> "%log%" echo Engine exit code %result%
popd
echo Traveler ended with exit code %result%.
if not "%result%"=="0" pause
exit /b %result%
