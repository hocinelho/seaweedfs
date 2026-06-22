@echo off
REM S3 gateway - the S3 API the ingest script talks to (port 8333).
REM Encryption at rest is ON here (-encryptVolumeData).
setlocal
cd /d "%~dp0.."
weed.exe s3 -ip=127.0.0.1 -port=8333 -filer=127.0.0.1:8888 -config="%~dp0..\s3.json" -encryptVolumeData=true
pause
