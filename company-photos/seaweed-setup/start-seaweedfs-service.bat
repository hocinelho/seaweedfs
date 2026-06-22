@echo off
REM ============================================================
REM  SeaweedFS - SERVICE mode (no prompt, logs to a file).
REM  Use this one with Task Scheduler or NSSM so SeaweedFS runs
REM  in the background and survives reboots. See INTEGRATION.md.
REM
REM  For interactive/first-time testing use start-seaweedfs.bat
REM  instead (it keeps the window open so you can watch it).
REM ============================================================
setlocal
cd /d "%~dp0"

if not exist "weed.exe" (
  echo weed.exe not found in %~dp0 >> "%~dp0seaweedfs.log"
  exit /b 1
)
if not exist "data" mkdir "data"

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
  -s3.encryptVolumeData=true ^
  >> "%~dp0seaweedfs.log" 2>&1
