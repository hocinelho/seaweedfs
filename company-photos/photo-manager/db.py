"""SQLite catalog: the searchable index over the photos.

SeaweedFS stores and serves the photo bytes; it cannot search. This
database is what makes photos findable - by name, date, camera, and
later by OCR text and AI caption. It uses FTS5 for fast text search.
"""
import sqlite3
from pathlib import Path

from config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS photos (
    id            TEXT PRIMARY KEY,   -- random UUID, the stable internal id
    sha256        TEXT UNIQUE,        -- content hash, used for dedup/resume
    stored_key    TEXT,              -- object key inside SeaweedFS
    bucket        TEXT,
    original_path TEXT,              -- where it was read from on the server
    filename      TEXT,
    ext           TEXT,
    size_bytes    INTEGER,
    width         INTEGER,
    height        INTEGER,
    taken_at      TEXT,              -- from EXIF, ISO 8601
    gps_lat       REAL,
    gps_lon       REAL,
    camera_make   TEXT,
    camera_model  TEXT,
    ocr_text      TEXT,              -- filled by the later OCR pass
    caption       TEXT,              -- filled by the later AI caption pass
    tags          TEXT,
    token         TEXT,              -- encrypted reference (see crypto.py)
    status        TEXT DEFAULT 'stored',
    indexed_at    TEXT
);
CREATE INDEX IF NOT EXISTS idx_photos_sha  ON photos(sha256);
CREATE INDEX IF NOT EXISTS idx_photos_path ON photos(original_path);
CREATE INDEX IF NOT EXISTS idx_photos_date ON photos(taken_at);

-- Full-text index. Kept in its own table and updated alongside `photos`.
CREATE VIRTUAL TABLE IF NOT EXISTS photos_fts USING fts5(
    photo_id UNINDEXED,
    filename,
    ocr_text,
    caption,
    tags,
    camera_model
);
"""


def connect() -> sqlite3.Connection:
    """Open (and lazily create) the catalog database."""
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False, timeout=30)
    conn.execute("PRAGMA journal_mode=WAL;")     # better concurrency for the ingest
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def fts5_available(conn: sqlite3.Connection) -> bool:
    """Most Windows Python builds ship FTS5, but verify rather than assume."""
    try:
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS _fts_probe USING fts5(x);")
        conn.execute("DROP TABLE IF EXISTS _fts_probe;")
        return True
    except sqlite3.OperationalError:
        return False
