@echo off
setlocal
set "CFG=%USERPROFILE%\.config\cameracut"
if not exist "%CFG%\cameracut_settings.py" (
  echo Run windows\install.bat first.
  pause
  exit /b 1
)
start "" python "%CFG%\cameracut_settings.py"
