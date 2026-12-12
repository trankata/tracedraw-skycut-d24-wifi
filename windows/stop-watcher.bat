@echo off
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^pythonw?\.exe$' -and $_.CommandLine -match 'd24_watch\.py' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
