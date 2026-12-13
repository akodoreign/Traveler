# Build the editor target and run the Traveler automation tests headless.
# Usage: powershell -File tools/run_tests.ps1 [-Filter Traveler.Phase1] [-NoBuild]
# Exit code 0 only if the build succeeds and every test passes. The Unreal editor must be closed (Live Coding blocks builds).
param(
    [string]$Filter = "Traveler",
    [switch]$NoBuild,
    [string]$Engine = "C:\Users\akodo\Epic Games\UE_5.9",
    [string]$LogDir = "E:\TravelerUnreal\testlogs"
)
$ErrorActionPreference = "Stop"
$project = Join-Path $PSScriptRoot "..\RokuganTraveler\RokuganTraveler.uproject" | Resolve-Path

if (-not $NoBuild) {
    & "$Engine\Engine\Build\BatchFiles\Build.bat" RokuganTravelerEditor Win64 Development -project="$project" -waitmutex
    if ($LASTEXITCODE -ne 0) { Write-Error "build failed ($LASTEXITCODE)"; exit 1 }
}

New-Item -ItemType Directory -Force $LogDir | Out-Null
$log = Join-Path $LogDir ("tests-{0:yyyyMMdd-HHmmss}.log" -f (Get-Date))
& "$Engine\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" $project -ExecCmds="Automation RunTests $Filter;Quit" `
    -unattended -nullrhi -nosplash -nosound -NoP4 -abslog="$log" | Out-Null
$code = $LASTEXITCODE

$passed = (Select-String -Path $log -Pattern 'Result=\{Success\}').Count
$failed = Select-String -Path $log -Pattern 'Result=\{Fail'
Select-String -Path $log -Pattern 'LogAutomationController: Error' | ForEach-Object { $_.Line }
Write-Output ("passed: {0}  failed: {1}  log: {2}" -f $passed, $failed.Count, $log)
if ($code -ne 0 -or $failed.Count -gt 0 -or $passed -eq 0) { exit 1 }
exit 0
