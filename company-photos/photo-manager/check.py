"""Preflight check.

Run this FIRST. It tells you exactly what is ready (OK) and what is not
(FAIL), so a long ingest does not fail halfway on a wrong key or a
service that is not running.

    python check.py
"""
import os

import config


def line(ok: bool, name: str, detail: str) -> bool:
    print(f"[{'OK  ' if ok else 'FAIL'}] {name:<13}-> {detail}")
    return ok


def main():
    ok = True

    # 1) SECRET_KEY
    key = config.SECRET_KEY
    if key and len(key) == 64:
        ok &= line(True, "SECRET_KEY", f"{len(key) // 2} bytes")
    else:
        ok &= line(
            False, "SECRET_KEY",
            'missing/short - run: python -c "import secrets;print(secrets.token_hex(32))"',
        )

    # 2) PHOTO_ROOT
    if os.path.isdir(config.PHOTO_ROOT):
        n = sum(
            1
            for _d, _s, fs in os.walk(config.PHOTO_ROOT)
            for f in fs
            if os.path.splitext(f)[1].lower() in config.IMAGE_EXTS
        )
        ok &= line(True, "PHOTO_ROOT", f"{config.PHOTO_ROOT}  ({n} images)")
    else:
        ok &= line(False, "PHOTO_ROOT", f"not found: {config.PHOTO_ROOT}")

    # 3) SQLite + FTS5
    try:
        import db as dbmod

        conn = dbmod.connect()
        dbmod.init_db(conn)
        ok &= line(dbmod.fts5_available(conn), "SQLite/FTS5", config.DB_PATH)
    except Exception as exc:
        ok &= line(False, "SQLite/FTS5", str(exc))

    # 4) SeaweedFS S3 gateway
    try:
        import s3store

        s3 = s3store.client()
        s3store.ensure_bucket(s3)
        s3.head_bucket(Bucket=config.S3_BUCKET)
        ok &= line(True, "SeaweedFS S3", f"{config.S3_ENDPOINT} (bucket '{config.S3_BUCKET}')")
    except Exception as exc:
        ok &= line(
            False, "SeaweedFS S3",
            f"{config.S3_ENDPOINT} - {type(exc).__name__} "
            f"(is SeaweedFS running? start-seaweedfs.bat)",
        )

    print()
    if ok:
        print("All green - run:  python ingest.py")
    else:
        print("Fix the FAIL line(s) above, then run check.py again.")


if __name__ == "__main__":
    main()
