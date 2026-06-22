@echo off
REM Master server - the coordinator that hands out file IDs (port 9333).
REM Start the four scripts in order: 1 -> 2 -> 3 -> 4, each in its own window.
setlocal
cd /d "%~dp0.."
if not exist "data\master" mkdir "data\master"
weed.exe master -ip=127.0.0.1 -port=9333 -mdir="%~dp0..\data\master"
pause
