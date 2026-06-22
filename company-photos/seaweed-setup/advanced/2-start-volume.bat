@echo off
REM Volume server - stores the actual photo bytes on disk (port 8080).
REM -max=0 lets it auto-grow based on free disk space.
setlocal
cd /d "%~dp0.."
if not exist "data\volume" mkdir "data\volume"
weed.exe volume -ip=127.0.0.1 -port=8080 -dir="%~dp0..\data\volume" -max=0 -master=127.0.0.1:9333
pause
