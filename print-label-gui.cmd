@echo off
rem Launch the PT-P300BT label printer GUI (double-click friendly).
rem Prefers pythonw.exe so no console window stays open.
setlocal
rem Python and cmd would otherwise look for modules and programs in the
rem working folder first.
set "PYTHONSAFEPATH=1"
set "NoDefaultCurrentDirectoryInExePath=1"
set "DIR=%~dp0"
rem In a source checkout the package runs from src without being installed.
if exist "%DIR%src" set "PYTHONPATH=%DIR%src"
if exist "%DIR%venv\Scripts\pythonw.exe" (
    start "" /D "%DIR%" "%DIR%venv\Scripts\pythonw.exe" -m printlabel.gui
    exit /b 0
)
if exist "%DIR%.venv\Scripts\pythonw.exe" (
    start "" /D "%DIR%" "%DIR%.venv\Scripts\pythonw.exe" -m printlabel.gui
    exit /b 0
)
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" /D "%DIR%" pythonw -m printlabel.gui
    exit /b 0
)
where python >nul 2>nul
if %errorlevel%==0 (
    start "" /D "%DIR%" python -m printlabel.gui
    exit /b 0
)
echo ERROR: Python not found. Install Python and ensure it is on PATH.
pause
exit /b 1
