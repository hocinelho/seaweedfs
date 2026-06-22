"""Best-effort metadata extraction from an image file.

This never raises: if a file cannot be parsed we just return blanks, so
the ingest keeps going and the photo is still stored and findable by name.
"""
from datetime import datetime

from PIL import ExifTags, Image

# Map human tag names -> EXIF numeric ids, once.
_TAGS = {name: num for num, name in ExifTags.TAGS.items()}
_GPSTAGS = ExifTags.GPSTAGS


def _to_degrees(value, ref) -> float | None:
    try:
        d, m, s = (float(x) for x in value)
        decimal = d + m / 60.0 + s / 3600.0
        if ref in ("S", "W"):
            decimal = -decimal
        return round(decimal, 6)
    except Exception:
        return None


def extract(path: str) -> dict:
    info = {
        "width": None, "height": None, "taken_at": None,
        "gps_lat": None, "gps_lon": None,
        "camera_make": None, "camera_model": None,
    }
    try:
        with Image.open(path) as im:
            info["width"], info["height"] = im.size
            exif = getattr(im, "_getexif", lambda: None)()
    except Exception:
        return info  # unreadable / unsupported format - keep blanks

    if not exif:
        return info

    def tag(name):
        return exif.get(_TAGS.get(name, -1))

    raw_dt = tag("DateTimeOriginal") or tag("DateTime")
    if raw_dt:
        for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
            try:
                info["taken_at"] = datetime.strptime(str(raw_dt).strip(), fmt).isoformat()
                break
            except ValueError:
                continue

    make = tag("Make")
    model = tag("Model")
    info["camera_make"] = str(make).strip() if make else None
    info["camera_model"] = str(model).strip() if model else None

    gps = tag("GPSInfo")
    if isinstance(gps, dict):
        g = {_GPSTAGS.get(k, k): v for k, v in gps.items()}
        if "GPSLatitude" in g and "GPSLongitude" in g:
            info["gps_lat"] = _to_degrees(g.get("GPSLatitude"), g.get("GPSLatitudeRef"))
            info["gps_lon"] = _to_degrees(g.get("GPSLongitude"), g.get("GPSLongitudeRef"))

    return info
