# Company Photos — encrypted, searchable photo store

An offline, free, self-hosted system to **store**, **encrypt**, and
**search** the company's photo archive on a Windows server.

```
            your existing photos (read-only)
                        |
                  [ ingest.py ]  ── parallel, resumable
                  /     |      \
        encrypt token   |   extract metadata (name, EXIF, date, GPS, camera)
              |         |        |
              v         v        v
   SeaweedFS (bytes, encrypted at rest)   +   SQLite catalog (searchable index)
              |                                        |
              +------------------ search.py / web UI --+
```

- **SeaweedFS** = the warehouse. Stores and serves the photo bytes,
  **encrypted at rest**. (Folder: `seaweed-setup/`.)
- **SQLite catalog** = the index. Makes photos findable by name, date,
  camera — and later by text inside them (OCR) and AI caption.
  (Folder: `photo-manager/`.)
- **Encrypted reference token** per photo: an opaque, non-guessable handle
  that hides the real storage path. (App-layer; see `photo-manager/crypto.py`.)

Your originals are only ever **read** — never modified or deleted by this tool.

## Repository layout

```
company-photos/
├─ seaweed-setup/      # run SeaweedFS on Windows (no Docker). Not a Python project.
│  ├─ start-seaweedfs.bat   # all-in-one: Master+Volume+Filer+S3, encryption on
│  ├─ s3.json               # S3 access keys (change these)
│  └─ advanced/             # the same stack split into 4 scripts (optional)
└─ photo-manager/      # the Python app — open THIS folder in PyCharm
   ├─ check.py               # run first: what's ready / not ready
   ├─ ingest.py              # store + index every photo (resumable)
   ├─ search.py              # find photos from the command line
   ├─ .env.example           # copy to .env and fill in
   └─ requirements.txt
```

## Quick start (Windows)

1. **Storage** — put `weed.exe` in `seaweed-setup/`, set the keys in
   `s3.json`, double-click `start-seaweedfs.bat`, leave it open.
   *(Details: `seaweed-setup/README.md`.)*
2. **App** — open `photo-manager/` in PyCharm, `pip install -r requirements.txt`,
   copy `.env.example` → `.env` and fill it in.
   *(Details: `photo-manager/README.md`.)*
3. **Go:**
   ```
   python check.py      # all green?
   python ingest.py     # store + index your photos
   python search.py invoice
   ```

## Deploying on the company server

Before you install on the company Windows server, read **[INTEGRATION.md](INTEGRATION.md)**.
It is the deployment playbook: a pre-install **conflict checklist** (ports,
disk, antivirus, permissions, long paths), how to run SeaweedFS as an
**always-on service**, an **offline/air-gapped** install, and — most
important — a **backup plan** (with encryption at rest, the filer metadata
holds the decryption keys, so losing it loses the photos).

## Roadmap

- [x] **Phase 1** — storage (SeaweedFS) + ingest + name/date/camera search + tokens
- [ ] **Pass 2** — OCR (Tesseract): search by text *inside* the image
- [ ] **Pass 3** — CLIP semantic search (switch catalog to PostgreSQL + pgvector)
- [ ] **Phase 2** — FastAPI search API + a PWA with a search box and thumbnails

## Security notes

- Back up the `SECRET_KEY` in `.env`. Losing it makes existing tokens
  unresolvable.
- `.env`, the SQLite `data/`, and `weed.exe` are git-ignored — they never
  get pushed to GitHub.
- Ingest temporarily doubles disk use (originals + encrypted copies). It is
  idempotent, so ingest in batches and reclaim space once verified.
