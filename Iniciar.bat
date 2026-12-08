@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 (
  python pc_doctor.py
) else (
  py -3 pc_doctor.py
)
if errorlevel 1 pause
