@echo off
rem Installer for the PT-P300BT label printer tools (Windows, double-click friendly).
rem   - installs the program into a virtual environment in %USERPROFILE%\PT-P300BT
rem   - copies the wrapper scripts there
rem   - creates a desktop shortcut for the GUI
rem
rem Usage:
rem   setup.cmd                     install to %USERPROFILE%\PT-P300BT + shortcut
rem   setup.cmd C:\some\dir         install to a custom directory (no shortcut)
setlocal
rem Python and cmd would otherwise look for modules and programs in the
rem working folder first.
set "PYTHONSAFEPATH=1"
set "NoDefaultCurrentDirectoryInExePath=1"
set "SRC=%~dp0"
set "DEST=%USERPROFILE%\PT-P300BT"
set "SHORTCUT=1"
if not "%~1"=="" (
    set "DEST=%~1"
    set "SHORTCUT=0"
)

where python >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python not found. Install it from https://www.python.org/downloads/
    echo        and check "Add python.exe to PATH" during setup, then rerun this script.
    pause
    exit /b 1
)

if not exist "%DEST%" mkdir "%DEST%"

rem Modules of older versions would shadow the installed package: "python -m"
rem looks in the working folder first.
for %%F in (printlabel.py printlabel_gui.py labelmaker.py labelmaker_encode.py ptcbp.py ptstatus.py printer_connection.py printer_profiles.py code128.py requirements.txt NotoEmoji-Regular.ttf) do (
    if exist "%DEST%\%%F" del /Q "%DEST%\%%F"
)

echo == Installing the program into %DEST%\venv
if not exist "%DEST%\venv\Scripts\python.exe" (
    python -m venv "%DEST%\venv"
    if errorlevel 1 (
        echo ERROR: could not create the virtual environment in %DEST%\venv
        pause
        exit /b 1
    )
)
rem Versions before 2.0.0 were installed under the name brother-labelprinter-cli.
"%DEST%\venv\Scripts\python.exe" -m pip uninstall --quiet --yes brother-labelprinter-cli >nul 2>&1
"%DEST%\venv\Scripts\python.exe" -m pip install --quiet "%SRC%.[all]"
if errorlevel 1 (
    echo ERROR: could not install the program from %SRC%
    pause
    exit /b 1
)

copy /Y "%SRC%print-label.ps1" "%DEST%\" >nul
copy /Y "%SRC%print-label.sh" "%DEST%\" >nul
copy /Y "%SRC%print-label-gui.cmd" "%DEST%\" >nul
copy /Y "%SRC%print-label-gui.sh" "%DEST%\" >nul

if "%SHORTCUT%"=="1" (
    echo == Creating desktop shortcut...
    powershell -NoProfile -Command ^
        "$ErrorActionPreference = 'Stop';" ^
        "try {" ^
        "  $ws = New-Object -ComObject WScript.Shell;" ^
        "  $lnk = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\PT-P300BT Label Printer.lnk');" ^
        "  $lnk.TargetPath = \"%DEST%\print-label-gui.cmd\";" ^
        "  $lnk.WorkingDirectory = \"%DEST%\";" ^
        "  $lnk.Description = 'Brother PT-P300BT label printer GUI';" ^
        "  $lnk.Save()" ^
        "} catch { Write-Host ('  [WARN] Could not create the shortcut: ' + $_.Exception.Message); exit 1 }"
    if errorlevel 1 (
        echo    Install continues; start the GUI from %DEST%\print-label-gui.cmd
    )
)

echo.
echo Done. Installed to %DEST%
if "%SHORTCUT%"=="1" echo A desktop shortcut "PT-P300BT Label Printer" was created.
echo Try:  "%DEST%\venv\Scripts\printlabel.exe" --version
echo       or double-click print-label-gui.cmd
echo.
pause
