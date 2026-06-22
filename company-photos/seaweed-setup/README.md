# seaweed-setup

The storage layer. These scripts run **SeaweedFS** on Windows as a plain
`weed.exe` binary — no Docker — fully offline after the first download.

> This folder is **not** a Python project. Keep it anywhere on the server.
> The `photo-manager` app talks to it over the S3 API on port 8333.

## One-time

1. Get `weed.exe`:
   - quickest: download the Windows build from the SeaweedFS releases page, **or**
   - build it from your fork (Go 1.25): `go build -o weed.exe ./weed`
2. Put `weed.exe` in **this** folder (next to `start-seaweedfs.bat`).
3. Open `s3.json` and change the two keys (`companykey` / `companysecret123`)
   to your own. **They must match the S3 keys in `photo-manager\.env`.**

## Run it

**Simple (recommended):** double-click **`start-seaweedfs.bat`**.
It starts Master + Volume + Filer + S3 in one window, with encryption at
rest on. Leave the window open — that window *is* the server.

| Service | URL |
|---------|-----|
| Master  | http://127.0.0.1:9333 |
| Volume  | http://127.0.0.1:8080 |
| Filer (web UI) | http://127.0.0.1:8888 |
| S3 API  | http://127.0.0.1:8333 |

**As a background service:** to run SeaweedFS always-on (survives reboots),
use `start-seaweedfs-service.bat` (no prompt, logs to `seaweedfs.log`) with
Task Scheduler or NSSM. Steps are in [../INTEGRATION.md](../INTEGRATION.md) §10.

**Advanced:** the `advanced\` folder has the same stack split into four
scripts (`1-master` → `2-volume` → `3-filer` → `4-s3`). Start them in order,
each in its own window. Use this only if you want to see each layer of the
diagram separately; otherwise the all-in-one is identical and easier.

## Verify it works

Open http://127.0.0.1:8888 in a browser — that's the Filer web UI. Once the
ingest has run, your photos appear under `photos/`. The raw bytes in
`data\` are encrypted ciphertext.

## Note on encryption

`-s3.encryptVolumeData=true` (all-in-one) / `-encryptVolumeData=true`
(the `4-start-s3.bat` script) turns on **encryption at rest**: SeaweedFS
encrypts the file data on the volume server. This is separate from the
per-photo token, which is an app-layer feature in `photo-manager`.
