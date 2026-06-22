@echo off
REM ============================================================
REM  SeaweedFS - all-in-one (Master + Volume + Filer + S3)
REM  This is the simplest way to run the whole stack in ONE
REM  window. Encryption at rest is ON (-s3.encryptVolumeData).
REM
REM  Leave this window OPEN while you work - it IS the server.
REM  Stop it with Ctrl+C or by closing the window.
REM ============================================================
setlocal
cd /d "%~dp0"

if not exist "weed.exe" (
  echo.
  echo   weed.exe was not found in this folder:
  echo     %~dp0
  echo.
  echo   Download the Windows build from the SeaweedFS releases page
  echo   (or build it from your fork^) and put weed.exe next to this file.
  echo.
  pause
  exit /b 1
)

if not exist "data" mkdir "data"

echo.
echo   Starting SeaweedFS...
echo     Master : http://127.0.0.1:9333
echo     Volume : http://127.0.0.1:8080
echo     Filer  : http://127.0.0.1:8888   (web UI)
echo     S3 API : http://127.0.0.1:8333
echo.

weed.exe server ^
  -dir="%~dp0data" ^
  -ip=127.0.0.1 ^
  -master.port=9333 ^
  -volume.port=8080 ^
  -volume.max=0 ^
  -filer ^
  -filer.port=8888 ^
  -s3 ^
  -s3.port=8333 ^
  -s3.config="%~dp0s3.json" ^
  -s3.encryptVolumeData=true

pause
