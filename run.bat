@echo off
title Hermes Desktop
cd /d "%~dp0"
echo Starting Hermes Desktop...
echo.
python launcher.py %*
echo.
echo Hermes shut down. Press any key to close.
pause >nul
