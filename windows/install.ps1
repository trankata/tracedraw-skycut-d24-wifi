# CameraCut D24 - Windows installer (user scope, no admin).
$ErrorActionPreference = "Stop"

$Repo   = Split-Path -Parent $PSScriptRoot
$Files  = Join-Path $Repo "files"
$HomeDir = $env:USERPROFILE
$Cfg    = Join-Path $HomeDir ".config\cameracut"
$Queue  = Join-Path $HomeDir ".cut-out"
$Startup = [Environment]::GetFolderPath("Startup")

function Find-Python {
    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) { return @{ Exe = $py.Source; Args = @("-3") } }
    $python = Get-Command python -ErrorAction SilentlyContinue
    if ($python) { return @{ Exe = $python.Source; Args = @() } }
    throw "Python 3.8+ is required. Install it from https://www.python.org/downloads/windows/"
}

$python = Find-Python
& $python.Exe @($python.Args) -c "import sys; raise SystemExit(0 if sys.version_info >= (3,8) else 1)" 2>$null
if ($LASTEXITCODE -ne 0) { throw "Python 3.8 or newer is required." }

Write-Host "CameraCut D24 - Windows installer"
Write-Host "  Python: $($python.Exe)"

New-Item -ItemType Directory -Force -Path $Cfg, $Queue, (Join-Path $Queue "queue"), (Join-Path $Queue "sent"), (Join-Path $Queue "failed") | Out-Null

# The VBA form reads Environ("HOME") and writes ~/.config/cameracut and ~/.cut-out.
# Windows does not define HOME by default, so define it for the current user.
[Environment]::SetEnvironmentVariable("HOME", $HomeDir, "User")
$env:HOME = $HomeDir

Copy-Item (Join-Path $Files "d24_watch.py") $Cfg -Force
Copy-Item (Join-Path $Files "d24_svg.py")  $Cfg -Force
Copy-Item (Join-Path $Files "cameracut_settings.py") $Cfg -Force
if (-not (Test-Path (Join-Path $Cfg "watch.json"))) {
    Copy-Item (Join-Path $Files "watch.json") $Cfg -Force
}
if (-not (Test-Path (Join-Path $Cfg "form.ini"))) {
    Copy-Item (Join-Path $Files "form.ini") $Cfg -Force
}
$VendorSrc = Join-Path $Files "vendor\svgelements"
$VendorDst = Join-Path $Cfg "vendor\svgelements"
if (Test-Path $VendorSrc) {
    New-Item -ItemType Directory -Force -Path (Split-Path $VendorDst) | Out-Null
    if (Test-Path $VendorDst) { Remove-Item $VendorDst -Recurse -Force }
    Copy-Item $VendorSrc $VendorDst -Recurse -Force
}

# VBA macro: try the usual TraceDraw macro folders.
$macroCandidates = @(
    (Join-Path $env:APPDATA "TraceDraw\macros"),
    (Join-Path $env:LOCALAPPDATA "TraceDraw\macros"),
    (Join-Path $env:ProgramFiles "TraceDraw\macros"),
    (Join-Path ${env:ProgramFiles(x86)} "TraceDraw\macros")
) | Where-Object { $_ -and (Test-Path $_) }

if (-not $macroCandidates) {
    $macroTarget = Join-Path $env:APPDATA "TraceDraw\macros"
    New-Item -ItemType Directory -Force -Path $macroTarget | Out-Null
    $macroCandidates = @($macroTarget)
    Write-Host "  NOTE: no existing TraceDraw macros folder found; created $macroTarget"
}
foreach ($dir in $macroCandidates) {
    Copy-Item (Join-Path $Files "frmCameraCut.gms") $dir -Force
    Write-Host "  macro: $dir\frmCameraCut.gms"
}

# Start the watcher invisibly at login via a VBS launcher.
$pythonw = Join-Path (Split-Path $python.Exe) "pythonw.exe"
if (-not (Test-Path $pythonw)) { $pythonw = $python.Exe }
$watchScript = Join-Path $Cfg "d24_watch.py"
$vbsPath = Join-Path $Startup "CameraCut-D24-Watcher.vbs"
$vbs = @"
Set sh = CreateObject("WScript.Shell")
sh.Run """$pythonw"" ""$watchScript""", 0, False
"@
Set-Content -Path $vbsPath -Value $vbs -Encoding ASCII
Write-Host "  startup: $vbsPath"

# Start it now too.
Start-Process -FilePath $pythonw -ArgumentList "`"$watchScript`"" -WindowStyle Hidden | Out-Null

Write-Host ""
Write-Host "Installed."
Write-Host "1. Restart TraceDraw so it sees HOME."
Write-Host "2. Run Tools > Macros > Run Macro > ShowCameraCut."
Write-Host "3. Set the D24 IP/port in the form and press Apply."
Write-Host "4. Press Send D24; the watcher sends the SVG over TCP."
Write-Host ""
Write-Host "Queue: $Queue\queue"
Write-Host "Log:   $Queue\watch.log"
Write-Host "Test:  Test-NetConnection 192.168.0.233 -Port 8080"
