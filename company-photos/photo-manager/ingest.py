"""Pass 1 ingest.

Walk the photo folder, store each image (encrypted at rest) in SeaweedFS,
extract basic metadata, mint an encrypted reference token, and index it
in the SQLite catalog.

Safe to re-run: it skips files already ingested (by path) and never
uploads the same content twice (by SHA-256). Your originals are only read,
never modified.

    python ingest.py
"""
import hashlib
import mimetypes
import os
import sys
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

from tqdm import tqdm

import config
import db as dbmod
import exif_util
import s3store
from crypto import make_token

BATCH = 200  # how many rows to write to SQLite at a time


def sha256_of(path: str, chunk: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def list_images(root: str):
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            if Path(name).suffix.lower() in config.IMAGE_EXTS:
                yield os.path.join(dirpath, name)


def storage_key(photo_id: str, ext: str, taken_at: str | None) -> str:
    """photos/YYYY/MM/<uuid><ext> - storage stays simple; search does the finding."""
    when = None
    if taken_at:
        try:
            when = datetime.fromisoformat(taken_at)
        except ValueError:
            when = None
    when = when or datetime.now()
    return f"photos/{when:%Y}/{when:%m}/{photo_id}{ext}"


def flush(conn, rows):
    conn.executemany(
        """INSERT OR IGNORE INTO photos
           (id, sha256, stored_key, bucket, original_path, filename, ext, size_bytes,
            width, height, taken_at, gps_lat, gps_lon, camera_make, camera_model,
            token, indexed_at)
           VALUES
           (:id,:sha256,:stored_key,:bucket,:original_path,:filename,:ext,:size_bytes,
            :width,:height,:taken_at,:gps_lat,:gps_lon,:camera_make,:camera_model,
            :token,:indexed_at)""",
        rows,
    )
    # Searchable text for Pass 1 = filename + camera. OCR/caption fill in later.
    conn.executemany(
        """INSERT INTO photos_fts (photo_id, filename, camera_model)
           VALUES (:id, :filename, :camera_model)""",
        rows,
    )
    conn.commit()


def main():
    if not os.path.isdir(config.PHOTO_ROOT):
        sys.exit(
            f"PHOTO_ROOT not found: {config.PHOTO_ROOT}\n"
            f"Edit PHOTO_ROOT in the .env file to point at your photos."
        )

    conn = dbmod.connect()
    dbmod.init_db(conn)

    # Resume sets: skip already-known paths, never re-upload known content.
    done_paths = {r[0] for r in conn.execute("SELECT original_path FROM photos")}
    seen_hashes = {r[0] for r in conn.execute("SELECT sha256 FROM photos")}

    files = [p for p in list_images(config.PHOTO_ROOT) if p not in done_paths]
    if not files:
        print("Nothing new to ingest - everything is already in the catalog.")
        return

    s3 = s3store.client()
    s3store.ensure_bucket(s3)

    hash_lock = threading.Lock()
    counts = {"stored": 0, "duplicate": 0, "error": 0}

    def work(path: str):
        digest = sha256_of(path)
        with hash_lock:
            if digest in seen_hashes:
                return ("duplicate", path, None)
            seen_hashes.add(digest)  # claim it so parallel duplicates don't double-upload

        photo_id = str(uuid.uuid4())
        ext = Path(path).suffix.lower()
        meta = exif_util.extract(path)
        key = storage_key(photo_id, ext, meta["taken_at"])
        content_type = mimetypes.guess_type(path)[0]
        s3store.upload(s3, key, path, content_type)

        row = {
            "id": photo_id,
            "sha256": digest,
            "stored_key": key,
            "bucket": config.S3_BUCKET,
            "original_path": path,
            "filename": os.path.basename(path),
            "ext": ext,
            "size_bytes": os.path.getsize(path),
            "width": meta["width"],
            "height": meta["height"],
            "taken_at": meta["taken_at"],
            "gps_lat": meta["gps_lat"],
            "gps_lon": meta["gps_lon"],
            "camera_make": meta["camera_make"],
            "camera_model": meta["camera_model"],
            "token": make_token(photo_id),
            "indexed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        return ("stored", path, row)

    print(
        f"Ingesting {len(files)} new image(s) from {config.PHOTO_ROOT} "
        f"using {config.WORKERS} workers..."
    )

    pending = []
    with ThreadPoolExecutor(max_workers=config.WORKERS) as pool:
        futures = {pool.submit(work, p): p for p in files}
        for fut in tqdm(as_completed(futures), total=len(futures), unit="img"):
            path = futures[fut]
            try:
                status, _p, row = fut.result()
            except Exception as exc:  # one bad file must not stop the run
                counts["error"] += 1
                tqdm.write(f"[ERROR] {path}: {exc}")
                continue
            counts[status] += 1
            if row:
                pending.append(row)
                if len(pending) >= BATCH:
                    flush(conn, pending)
                    pending.clear()
    if pending:
        flush(conn, pending)
        pending.clear()

    total = conn.execute("SELECT COUNT(*) FROM photos").fetchone()[0]
    print(
        f"\nDone.  stored={counts['stored']}  "
        f"duplicates_skipped={counts['duplicate']}  errors={counts['error']}"
    )
    print(f"Catalog now holds {total} photo(s).")
    print(f'Try a search:  python search.py {os.path.basename(config.PHOTO_ROOT) or "photo"}')


if __name__ == "__main__":
    main()
