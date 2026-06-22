# Deploying on the company Windows server — install guide + conflict study

This is the deployment playbook: how to install the system on the company
server, **every conflict to check for first**, how to run it as an
always-on service, how to install it offline, and how to back it up so you
never lose photos.

> **Scope assumptions** (from our design): single Windows server, offline
> (no internet after setup), photos already exist on the server, one
> instance, search powered by the local catalog. Override any of these and
> tell me — several items below change with scale.

---

## 0. What actually runs (and what searches)

| Piece | Comes from | Job |
|-------|-----------|-----|
| `weed.exe server` | **SeaweedFS** | stores + serves photo bytes, **encrypted at rest**, over an S3 API |
| Filer web UI (`:8888`) | **SeaweedFS** | browse stored files by path |
| presigned URLs, S3 API, TTL/lifecycle | **SeaweedFS** | share links, programmatic access |
| `ingest.py` / SQLite catalog | **our app** | the **search index** + the encrypted reference tokens |
| OCR / CLIP (later) | **our app** | search by *what is inside* a photo |

> ⚠️ **Honest point:** SeaweedFS does **not** search by content. It is the
> warehouse. *All* "find any photo by name / text / what's inside" comes
> from our catalog. So the catalog and SeaweedFS must both be deployed and
> both be backed up.

---

## 1. Pre-install conflict checklist (do this first)

Run through every line **before** installing. Most production headaches are here.

- [ ] **Ports free?** See the port table in §2 and check each one.
- [ ] **Disk space** ≥ ~2× the photo archive on the target drive (ingest
      temporarily holds originals **and** encrypted copies — see §5).
- [ ] **Target drive is NOT C:** for a large archive (keep the OS drive free).
- [ ] **Service account** has **read** access to the photo folder and
      **read/write** to the SeaweedFS data folder.
- [ ] **Antivirus exclusions** added for `weed.exe` and the data folder (§7).
- [ ] **Unsigned-binary policy**: corporate AppLocker/SmartScreen may block
      `weed.exe`. Get IT to whitelist it (or build + sign from your fork).
- [ ] **Long paths**: if any photo path exceeds 260 chars, enable Windows
      long paths (§4).
- [ ] **Python 3.11+ installed** (for the ingest/search app).
- [ ] **A safe place to store the `SECRET_KEY` and the backups** (§8, §9).

---

## 2. Network ports — the #1 conflict source

Default ports the all-in-one uses (HTTP) plus the gRPC ports SeaweedFS opens
automatically (HTTP port **+ 10000**):

| Service | HTTP | gRPC (auto = +10000) | Common clashes |
|---------|------|----------------------|----------------|
| Master  | 9333 | 19333 | usually free |
| Volume  | **8080** | 18080 | **HIGH risk** — Tomcat, Jenkins, many dev/web apps use 8080 |
| Filer   | 8888 | 18888 | Jupyter, some proxies |
| S3 API  | 8333 | (disabled by default) | usually free |
| FastAPI (later) | 8000/8001 | – | dev servers |

**Check each port (PowerShell):**
```powershell
Get-NetTCPConnection -LocalPort 9333,8080,8888,8333 -ErrorAction SilentlyContinue
# or:  netstat -ano | findstr ":8080 :8888 :8333 :9333"
```
If a port is taken, change it in `seaweed-setup\start-seaweedfs.bat`
(`-volume.port=`, `-filer.port=`, etc.) **and** make sure the matching
gRPC port (+10000) is also free. If you change the S3 port, update
`S3_ENDPOINT` in `photo-manager\.env` to match.

---

## 3. Keep it private (binding & firewall)

The scripts bind to **`-ip=127.0.0.1`** on purpose: SeaweedFS (including the
S3 API with your keys and the filer UI) is reachable **only from the server
itself**. For an offline single-server tool, leave it this way.

- **Do not** change to `0.0.0.0` unless you must, and never expose `:8333`
  (S3) or `:8888` (filer UI) to the network — they would let anyone read all
  photos.
- If other machines need access later, expose **only the future FastAPI**
  (port 8000, with login) and keep SeaweedFS internal behind it.
- Windows Firewall: no inbound rules are needed while everything is local.

---

## 4. Windows file & path gotchas

- **Long paths (> 260 chars):** enable once, as admin:
  ```powershell
  New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" `
    -Name LongPathsEnabled -Value 1 -PropertyType DWORD -Force
  ```
- **Network share as photo source** (`\\server\share\photos`): works, but
  the service account must have read access to the share, and ingest is
  slower over the network. Prefer local disk if possible.
- **Unicode filenames** (German umlauts, Arabic, etc.): fully supported —
  filenames are stored as text in the catalog, and the storage key is a
  random UUID (not the filename), so odd characters never break S3.
- **Files locked by other apps:** ingest only **reads**; a momentarily
  locked file is logged as one error and skipped — re-run later to pick it up.
- **Originals are never modified or deleted** by this tool.

---

## 5. Disk space planning

Ingest **copies** each photo into SeaweedFS, so during ingest you need:

```
free space needed  ≈  size of the batch you ingest  (originals stay in place)
steady state       ≈  ~1× archive (encrypted copies) + small catalog
```

Strategy for a large archive: ingest in **batches**, verify in the filer UI,
then delete the originals for that batch to reclaim space (the ingest is
idempotent and resumable, so this is safe). After that, SeaweedFS is the
single encrypted source of truth.

---

## 6. The catalog database (SQLite) — limits & when to switch

- SQLite (WAL mode) easily handles **millions** of rows and fast full-text
  search for a single-server tool. Fine for ingest (one writer) + many
  readers (the web UI later).
- **Switch to PostgreSQL** when you hit either: (a) **CLIP semantic search**
  (needs `pgvector`), or (b) **many users writing concurrently**. The schema
  is written so this is an additive migration, not a rebuild.

---

## 7. Antivirus / endpoint protection

Corporate AV can (a) quarantine the unsigned `weed.exe`, or (b) slow things
to a crawl by scanning every chunk written to the data folder. Ask IT to add
**exclusions** for:

- the `weed.exe` file, and
- the SeaweedFS **data folder** (e.g. `D:\seaweedfs\data`).

---

## 8. Offline / air-gapped install

Do these on an internet-connected machine, copy to the server on a USB/share:

1. **weed.exe** — download the Windows build once (or build from your fork:
   `go build -o weed.exe ./weed`).
2. **Python** — download the offline installer.
3. **Python packages** — pre-download the wheels:
   ```
   pip download -r requirements.txt -d wheels
   ```
   Then on the server:
   ```
   pip install --no-index --find-links wheels -r requirements.txt
   ```
4. **Tesseract** (only for the later OCR pass) — offline installer + the
   language data you need (`eng`, `deu`, `ara`).
5. **CLIP model files** (only for the later semantic pass) — download ahead.

After this first copy, the whole system runs with **no internet**.

---

## 9. Backup & disaster recovery  ⚠️ READ THIS

Because data is **encrypted at rest**, the decryption keys matter as much as
the bytes. With `-s3.encryptVolumeData=true`, SeaweedFS stores each chunk's
key (`cipher_key`) **inside the filer metadata** — *not* on the volume. So:

> **Losing the filer metadata = losing the photos**, even though the volume
> files still exist. Back up the filer metadata.

In the all-in-one layout everything lives under one folder, which makes this
simple. **Back up all four of these together:**

| What | Where (all-in-one) | Why |
|------|--------------------|-----|
| Filer metadata + volume data | the whole `seaweed-setup\data\` folder | the encrypted bytes **and** their keys |
| Search catalog | `photo-manager\data\catalog.db` (+ `-wal`, `-shm`) | the index / tokens map |
| `SECRET_KEY` | `photo-manager\.env` (store a copy in a vault) | resolves the per-photo tokens |
| `s3.json` keys | `seaweed-setup\s3.json` | S3 access |

**How:** stop the SeaweedFS window (or service) for a consistent copy, then
copy `data\` and `catalog.db` to backup storage; or use VSS/volume snapshots
for a hot copy. Test a restore once.

**Good news on the token key:** if you lose only the `SECRET_KEY`, the photos
are **not** lost — the catalog still has each photo's `stored_key`, so they're
recoverable directly from SeaweedFS. Losing the key only invalidates the
opaque tokens already handed out (you'd re-mint them).

---

## 10. Run SeaweedFS as an always-on service (survives reboot)

Use the no-prompt, logging launcher `seaweed-setup\start-seaweedfs-service.bat`
(it's the same command without `pause`, writing to `seaweedfs.log`).

**Option A — Task Scheduler (built in, no extra download, offline-friendly):**
```
schtasks /Create /TN "SeaweedFS" /SC ONSTART /RL HIGHEST /RU SYSTEM ^
  /TR "C:\path\to\seaweed-setup\start-seaweedfs-service.bat"
```
Then `schtasks /Run /TN "SeaweedFS"` to start it now. (Run as a dedicated
service account instead of SYSTEM if it needs network-share access.)

**Option B — NSSM (cleaner service semantics, needs `nssm.exe`):**
```
nssm install SeaweedFS "C:\path\to\seaweed-setup\start-seaweedfs-service.bat"
nssm set SeaweedFS AppDirectory "C:\path\to\seaweed-setup"
nssm start SeaweedFS
```
NSSM restarts the process automatically if it ever crashes.

The Python **ingest** is a batch job, not a service — run it on demand, or
schedule a nightly Task Scheduler task to pick up newly added photos
(re-running is safe and only processes new files).

---

## 11. How other company apps integrate with this

Three ways another internal app can reference a photo, from most to least
recommended:

1. **Encrypted token → (future) API** — the other app stores the opaque
   `token`; to display a photo it calls our FastAPI, which resolves the token
   and streams the image (or returns a short-lived presigned URL). The real
   path is never exposed and photos can't be enumerated. *(Needs Phase 2.)*
2. **Presigned URL** — generate a time-limited SeaweedFS S3 URL to embed in
   an email/report; it stops working after it expires.
3. **Direct S3 (internal only)** — another backend on the same server reads
   from `:8333` with the S3 keys. Never expose these keys to clients.

---

## 12. Updating SeaweedFS later

1. Stop the service. 2. Replace `weed.exe`. 3. Start the service.
Pin a known-good version (or your fork's commit) and read release notes
before jumping major versions. The on-disk format is stable across minor
versions.

---

## 13. Quick "is it healthy?" checks

- Filer UI loads at `http://127.0.0.1:8888` and shows files under `photos/`.
- `python check.py` is all green.
- Master status: `http://127.0.0.1:9333/cluster/status`.
- The raw files under `seaweed-setup\data\` are unreadable ciphertext.
