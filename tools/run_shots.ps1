# Run the game windowed with a scripted list of console commands, then collect the screenshots it takes.
# Usage: powershell -File tools/run_shots.ps1 -Commands "TravelerAfter 3 TravelerShot+field,TravelerAfter 6 quit" [-Map /Game/Dev/Maps/Dev_Field]
# Screenshots (TravelerShot) land in RokuganTraveler/Saved/Screenshots/Traveler; the log goes to E:\TravelerUnreal\testlogs.
param(
    [Parameter(Mandatory = $true)][string]$Commands,
    [string]$Map = "/Game/Dev/Maps/Dev_Field",
    [int]$ResX = 1600,
    [int]$ResY = 900,
    [int]$TimeoutSeconds = 180,
    [string]$Engine = "C:\Users\akodo\Epic Games\UE_5.9",
    [string]$LogDir = "E:\TravelerUnreal\testlogs"
)
$ErrorActionPreference = "Stop"
$project = Join-Path $PSScriptRoot "..\RokuganTraveler\RokuganTraveler.uproject" | Resolve-Path
$shots = Join-Path $PSScriptRoot "..\RokuganTraveler\Saved\Screenshots\Traveler"
if (Test-Path $shots) { Remove-Item -Recurse -Force $shots }
New-Item -ItemType Directory -Force $LogDir | Out-Null
$log = Join-Path $LogDir ("shots-{0:yyyyMMdd-HHmmss}.log" -f (Get-Date))

$launch = @("$project", $Map, "-game", "-windowed", "-ResX=$ResX", "-ResY=$ResY", "-nosplash", "-NoSound", "-NoP4",
          "-abslog=`"$log`"", "-ExecCmds=`"$Commands`"")   # Start-Process doesn't quote arguments itself
$p = Start-Process -FilePath "$Engine\Engine\Binaries\Win64\UnrealEditor.exe" -ArgumentList $launch -PassThru
if (-not $p.WaitForExit($TimeoutSeconds * 1000)) {
    Stop-Process -Id $p.Id -Force
    Write-Output "timed out after $TimeoutSeconds s (process stopped)"
}
Select-String -Path $log -Pattern 'TravelerShot|TravelerReport|Error:|Warning: .*Traveler' | ForEach-Object { $_.Line }
Get-ChildItem $shots -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }
Write-Output "log: $log"
