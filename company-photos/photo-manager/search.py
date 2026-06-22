"""Quick command-line search over the catalog.

This proves the search index works before we build the web UI.

    python search.py invoice
    python search.py "fiber cabinet"
"""
import sys

import db as dbmod


def main():
    if len(sys.argv) < 2:
        sys.exit('Usage: python search.py "what you are looking for"')

    query = " ".join(sys.argv[1:]).strip()
    conn = dbmod.connect()

    rows = []
    # Prefix match on the full-text index (filename / OCR / caption / tags / camera).
    try:
        rows = conn.execute(
            """SELECT p.filename, p.taken_at, p.camera_model, p.token, p.stored_key
               FROM photos_fts f
               JOIN photos p ON p.id = f.photo_id
               WHERE photos_fts MATCH ?
               LIMIT 50""",
            (query + "*",),
        ).fetchall()
    except Exception:
        pass  # fall through to LIKE if the FTS query syntax is rejected

    if not rows:
        like = f"%{query}%"
        rows = conn.execute(
            """SELECT filename, taken_at, camera_model, token, stored_key
               FROM photos
               WHERE filename LIKE ? OR camera_model LIKE ?
               LIMIT 50""",
            (like, like),
        ).fetchall()

    if not rows:
        print("No matches.")
        return

    print(f"{len(rows)} match(es):\n")
    for r in rows:
        print(f"- {r['filename']}   (taken: {r['taken_at'] or '?'}"
              f"{', ' + r['camera_model'] if r['camera_model'] else ''})")
        print(f"    token: {r['token']}")


if __name__ == "__main__":
    main()
