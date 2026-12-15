@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Preparando Python 3.14 / Setting up Python 3.14...
 py -3.14 -m venv .venv
 if errorlevel 1 goto error
)
if not exist ".venv\bridge-0.1.2.ready" (
 .venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements.txt
 if errorlevel 1 goto error
 .venv\Scripts\python.exe lan.py --test
 if errorlevel 1 goto error
 echo ready > .venv\bridge-0.1.2.ready
)
.venv\Scripts\python.exe lan.py --choose --offer-background
if errorlevel 1 goto error
exit /b 0
:error
echo Consulte README.md / See README.md
pause
exit /b 1
