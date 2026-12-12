@echo off
setlocal
set "CFG=%USERPROFILE%\.config\cameracut"
if not exist "%CFG%\d24_watch.py" (
  echo Run install.bat first.
  pause
  exit /b 1
)
where pythonw >nul 2>&1
if errorlevel 1 (
  start "" python "%CFG%\d24_watch.py"
) else (
  start "" pythonw "%CFG%\d24_watch.py"
)
