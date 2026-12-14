@echo off
title Magnum Opus 4.0 - Quantum Simulator Launcher
color 0B

echo =========================================================
echo       Magnum Opus 4.0 - 25-Qubit Simulator Engine
echo =========================================================
echo.
echo Checking dependencies...
pip install -q flask cirq qiskit-aer numpy

echo.
echo Launching the Control Panel Backend...
echo The web interface will open automatically in your browser.
echo Do not close this window while running simulations!
echo.

:: Wait for a second, then open the browser
start http://127.0.0.1:5000

:: Run the Flask App
python app.py

pause
