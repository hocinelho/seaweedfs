# photo-manager (Phase 1)

The Python side: it walks your photo folder, stores each image **encrypted
at rest** in SeaweedFS, extracts basic metadata, mints an **encrypted
reference token** per photo, and indexes everything in a local **SQLite**
catalog you can search.

## You only ever run three files

| File | What it does |
|------|--------------|
| `check.py`  | Preflight. Tells you what is ready (OK) / not ready (FAIL). **Run first.** |
| `ingest.py` | The real work: store + index every photo. Safe to re-run anytime. |
| `search.py` | Find photos from the command line (proves search works). |

The other files (`config.py`, `db.py`, `crypto.py`, `s3store.py`,
`exif_util.py`) are the building blocks those three use. You don't run them
directly.

## Setup in PyCharm

1. **Open** this `photo-manager` folder in PyCharm (it makes a virtualenv for you).
2. **Install deps** — click the banner on `requirements.txt`, or in the terminal:
   ```
   pip install -r requirements.txt
   ```
3. **Make your `.env`** — copy `.env.example` to `.env`, then fill in:
   - `PHOTO_ROOT` — a folder with ~10 test images first (not the whole archive yet)
   - `SECRET_KEY` — generate with:
     ```
     python -c "import secrets;print(secrets.token_hex(32))"
     ```
   - the S3 keys — must match `seaweed-setup\s3.json`
4. **Start SeaweedFS** — run `..\seaweed-setup\start-seaweedfs.bat` and leave it open.
5. **Check, then ingest:**
   ```
   python check.py
   python ingest.py
   python search.py test
   ```

## How the "encrypted reference" works

Each photo gets a random UUID. The **token** is `AES-GCM(uuid)` — we encrypt
the id, never the storage path. So a token reveals nothing, cannot be
guessed to reach other photos, and the storage can be moved or re-keyed
later without breaking tokens already handed out. (See `crypto.py`.)

Encryption **at rest** is separate and handled by SeaweedFS itself
(`-s3.encryptVolumeData=true`), so the bytes on disk are ciphertext too.

## Two things to remember

- **Back up your `SECRET_KEY`.** Lose it and the tokens can't be resolved.
- Ingesting copies photos into SeaweedFS, so disk use temporarily doubles.
  The ingest is idempotent — do it in batches, verify, then reclaim space.

## What comes next

- **Pass 2 — OCR** (`pytesseract`): read text inside images into `ocr_text`.
- **Pass 3 — semantic** (CLIP): "describe it and find it" (this is when we
  switch the catalog to PostgreSQL + pgvector).
- **Phase 2 — web API + PWA**: a browser search box with thumbnails.
