@echo off
setlocal
title USB Mouse Simulator - Futuristic Control Deck

set "SCRIPT_DIR=%~dp0"
set "EXE=%SCRIPT_DIR%dist\\USBMouseSimulator.exe"
set "PYTHONW=C:\\Users\\atkac\\AppData\\Local\\Programs\\Python\\Python314\\pythonw.exe"

pushd "%SCRIPT_DIR%"

echo ============================================================
echo USB Mouse Simulator (Hardware-Level Input)
echo Futuristic GUI with start / pause / stop controls
echo ============================================================
echo.

if exist "%EXE%" (
    echo Launching packaged executable...
    start "" /D "%SCRIPT_DIR%" "%EXE%"
    popd
    goto :eof
)

if exist "%PYTHONW%" (
    set "RUNTIME=%PYTHONW%"
) else (
    set "RUNTIME=pythonw"
)

echo Launching via Python interpreter...
start "" /D "%SCRIPT_DIR%" "%RUNTIME%" "%SCRIPT_DIR%nosleep_usb.py"
echo.
echo Tip: Build the fast-start EXE locally with:
echo    "%RUNTIME%" -m pip install --upgrade pyinstaller
echo    "%RUNTIME%" -m pyinstaller --noconsole --onefile --name USBMouseSimulator nosleep_usb.py
echo.
popd
endlocal
