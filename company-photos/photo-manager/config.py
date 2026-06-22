"""Central configuration, loaded once from the .env file.

Every other module imports its settings from here, so there is a single
place to change paths, keys and ports.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load the .env file that sits next to this file (the photo-manager folder).
HERE = Path(__file__).resolve().parent
ENV_PATH = HERE / ".env"
load_dotenv(ENV_PATH)


def _get(name: str, default: str = "") -> str:
    value = os.getenv(name, default)
    return value if value is not None else default


# ---- Where your photos currently live (read-only; originals never change) ----
PHOTO_ROOT = _get("PHOTO_ROOT", r"D:\company-photos")

# ---- SeaweedFS S3 gateway (must match seaweed-setup\s3.json) ----
S3_ENDPOINT = _get("S3_ENDPOINT", "http://127.0.0.1:8333")
S3_ACCESS_KEY = _get("S3_ACCESS_KEY", "companykey")
S3_SECRET_KEY = _get("S3_SECRET_KEY", "companysecret123")
S3_BUCKET = _get("S3_BUCKET", "photos")
S3_REGION = _get("S3_REGION", "us-east-1")

# ---- Local SQLite catalog (the search index) ----
DB_PATH = _get("DB_PATH", str(HERE / "data" / "catalog.db"))

# ---- 32-byte key as 64 hex chars; locks/unlocks the per-photo tokens ----
SECRET_KEY = _get("SECRET_KEY", "")

# ---- How many photos to process in parallel ----
try:
    WORKERS = int(_get("WORKERS", "8"))
except ValueError:
    WORKERS = 8

# File types we treat as photos.
IMAGE_EXTS = {
    ".jpg", ".jpeg", ".png", ".gif", ".bmp",
    ".tif", ".tiff", ".webp", ".heic",
}
