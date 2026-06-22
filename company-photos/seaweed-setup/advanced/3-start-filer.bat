@echo off
REM Filer server - maps paths to file IDs and serves the web UI (port 8888).
setlocal
cd /d "%~dp0.."
weed.exe filer -ip=127.0.0.1 -port=8888 -master=127.0.0.1:9333
pause
