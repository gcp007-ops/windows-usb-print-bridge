@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Use Start.cmd first / Execute Start.cmd primeiro.
) else (
 .venv\Scripts\python.exe bridge_control.py
)
pause
