import json
import os
import sys

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from database import get_conn, init_db

MAPPING = {
    "blog.json": "blogs",
    "research.json": "research",
    "experience.json": "experiences",
    "apps.json": "apps",
    "users.json": "users",
}


def _camel_to_snake(name):
    import re
    s1 = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def migrate():
    init_db()
    conn = get_conn()

    for filename, table in MAPPING.items():
        path = os.path.join(DATA_DIR, filename)
        if not os.path.exists(path):
            print(f"[SKIP] {filename} — not found")
            continue

        with open(path) as f:
            rows = json.load(f)

        if not rows:
            print(f"[SKIP] {filename} — empty")
            continue

        count = 0
        for row in rows:
            snaked = {}
            for key, value in row.items():
                db_key = _camel_to_snake(key)
                if db_key == "tags" and isinstance(value, list):
                    snaked[db_key] = json.dumps(value)
                elif db_key == "published" and isinstance(value, bool):
                    snaked[db_key] = 1 if value else 0
                else:
                    snaked[db_key] = value

            columns = ", ".join(snaked.keys())
            placeholders = ", ".join("?" for _ in snaked)
            try:
                conn.execute(
                    f"INSERT OR IGNORE INTO {table} ({columns}) VALUES ({placeholders})",
                    tuple(snaked.values()),
                )
                count += 1
            except Exception as e:
                print(f"[ERR] {filename}: {e}")

        conn.commit()
        print(f"[OK] {filename} → {table}: {count} rows inserted")

    conn.close()
    print("\nDone. Database created at data/database.db")


if __name__ == "__main__":
    migrate()
