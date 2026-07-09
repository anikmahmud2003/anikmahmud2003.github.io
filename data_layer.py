import json
import os
import re
from datetime import datetime

from database import get_conn, init_db

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def _auto_migrate():
    conn = get_conn()
    cursor = conn.cursor()

    json_files = {
        "blogs": "blog.json",
        "research": "research.json",
        "experiences": "experience.json",
        "apps": "apps.json",
        "users": "users.json",
    }

    for table, filename in json_files.items():
        path = os.path.join(DATA_DIR, filename)
        if not os.path.exists(path):
            continue
        count = cursor.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        if count > 0:
            continue
        with open(path) as f:
            rows = json.load(f)
        for row in rows:
            snaked = {}
            for key, value in row.items():
                db_key = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", key)
                db_key = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", db_key).lower()
                if db_key == "tags" and isinstance(value, list):
                    snaked[db_key] = json.dumps(value)
                elif db_key == "published" and isinstance(value, bool):
                    snaked[db_key] = 1 if value else 0
                else:
                    snaked[db_key] = value
            cols = ", ".join(snaked.keys())
            vals = ", ".join("?" for _ in snaked)
            try:
                cursor.execute(
                    f"INSERT OR IGNORE INTO {table} ({cols}) VALUES ({vals})",
                    tuple(snaked.values()),
                )
            except Exception:
                pass
        conn.commit()
    conn.close()


def _init():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
    init_db()
    _auto_migrate()


def _camel_to_snake(name):
    s1 = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s1).lower()


def _map_row(row):
    result = {}
    for key, value in dict(row).items():
        camel_key = re.sub(r"_([a-z])", lambda m: m.group(1).upper(), key)
        if camel_key == "tags" and isinstance(value, str):
            result[camel_key] = json.loads(value)
        elif camel_key == "published" and isinstance(value, (int, bool)):
            result[camel_key] = bool(value)
        else:
            result[camel_key] = value
    return result


def _rows_to_list(rows):
    return [_map_row(r) for r in rows]


def _insert(table, data, exclude_keys=None):
    exclude = set(exclude_keys or [])
    snaked = {}
    for key, value in data.items():
        if key in exclude:
            continue
        db_key = _camel_to_snake(key)
        if key == "tags":
            snaked[db_key] = json.dumps(value or [])
        elif key == "published":
            snaked[db_key] = 1 if value else 0
        else:
            snaked[db_key] = value
    if "id" not in snaked and "id" not in exclude:
        snaked["id"] = generate_id()

    columns = ", ".join(snaked.keys())
    placeholders = ", ".join("?" for _ in snaked)
    conn = get_conn()
    conn.execute(
        f"INSERT OR REPLACE INTO {table} ({columns}) VALUES ({placeholders})",
        tuple(snaked.values()),
    )
    conn.commit()
    conn.close()


def _update(table, row_id, data):
    if not data:
        return None
    conn = get_conn()
    existing = conn.execute(
        f"SELECT * FROM {table} WHERE id = ?", (row_id,)
    ).fetchone()
    if not existing:
        conn.close()
        return None

    sets = []
    values = []
    for key, value in data.items():
        if key == "id":
            continue
        db_key = _camel_to_snake(key)
        if key == "tags":
            sets.append(f"{db_key} = ?")
            values.append(json.dumps(value or []))
        elif key == "published":
            sets.append(f"{db_key} = ?")
            values.append(1 if value else 0)
        elif key == "updatedAt":
            sets.append("updated_at = ?")
            values.append(value)
        else:
            if db_key.startswith("_"):
                db_key = db_key[1:]
            sets.append(f"{db_key} = ?")
            values.append(value)

    sets.append("updated_at = ?")
    values.append(datetime.now().isoformat())
    values.append(row_id)

    conn.execute(
        f"UPDATE {table} SET {', '.join(sets)} WHERE id = ?", tuple(values)
    )
    conn.commit()

    row = conn.execute(
        f"SELECT * FROM {table} WHERE id = ?", (row_id,)
    ).fetchone()
    conn.close()
    return _map_row(row) if row else None


def _delete(table, row_id):
    conn = get_conn()
    conn.execute(f"DELETE FROM {table} WHERE id = ?", (row_id,))
    conn.commit()
    conn.close()
    return True


def _get_all(table, order="created_at DESC"):
    conn = get_conn()
    rows = conn.execute(
        f"SELECT * FROM {table} ORDER BY {order}"
    ).fetchall()
    conn.close()
    return _rows_to_list(rows)


def _get_by_slug(table, slug):
    conn = get_conn()
    row = conn.execute(
        f"SELECT * FROM {table} WHERE slug = ?", (slug,)
    ).fetchone()
    conn.close()
    return _map_row(row) if row else None


def _get_by_id(table, row_id):
    conn = get_conn()
    row = conn.execute(
        f"SELECT * FROM {table} WHERE id = ?", (row_id,)
    ).fetchone()
    conn.close()
    return _map_row(row) if row else None


def format_date(date_string):
    try:
        dt = datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        return dt.strftime("%B %d, %Y")
    except (ValueError, AttributeError):
        try:
            dt = datetime.strptime(date_string, "%Y-%m-%d")
            return dt.strftime("%B %d, %Y")
        except (ValueError, AttributeError):
            return date_string


def slugify(text):
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"^-+|-+$", "", text)
    return text


def generate_id():
    return hex(int(datetime.now().timestamp() * 1000000))[2:] + os.urandom(4).hex()


# -- Blog --

def get_blogs():
    return _get_all("blogs")


def get_blog_by_slug(slug):
    return _get_by_slug("blogs", slug)


def get_blog_by_id(blog_id):
    return _get_by_id("blogs", blog_id)


def create_blog(data):
    blog = {
        "id": data.get("id", generate_id()),
        "title": data["title"],
        "slug": data["slug"],
        "excerpt": data.get("excerpt", ""),
        "content": data.get("content", ""),
        "category": data.get("category", "General"),
        "tags": data.get("tags", []),
        "coverImage": data.get("coverImage", ""),
        "published": data.get("published", False),
        "createdAt": data.get("createdAt", datetime.now().isoformat()),
        "updatedAt": data.get("updatedAt", datetime.now().isoformat()),
    }
    _insert("blogs", blog)
    return blog


def update_blog(blog_id, data):
    return _update("blogs", blog_id, data)


def delete_blog(blog_id):
    return _delete("blogs", blog_id)


# -- Research --

def get_research():
    return _get_all("research")


def get_research_by_slug(slug):
    return _get_by_slug("research", slug)


def get_research_by_id(rid):
    return _get_by_id("research", rid)


def create_research(data):
    article = {
        "id": data.get("id", generate_id()),
        "title": data["title"],
        "slug": data["slug"],
        "abstract": data.get("abstract", ""),
        "content": data.get("content", ""),
        "journal": data.get("journal", ""),
        "authors": data.get("authors", ""),
        "publishedDate": data.get("publishedDate", ""),
        "doi": data.get("doi", ""),
        "coverImage": data.get("coverImage", ""),
        "published": data.get("published", False),
        "createdAt": data.get("createdAt", datetime.now().isoformat()),
        "updatedAt": data.get("updatedAt", datetime.now().isoformat()),
    }
    _insert("research", article)
    return article


def update_research(rid, data):
    return _update("research", rid, data)


def delete_research(rid):
    return _delete("research", rid)


# -- Experience --

def get_experiences():
    return _get_all("experiences")


def get_experience_by_slug(slug):
    return _get_by_slug("experiences", slug)


def get_experience_by_id(eid):
    return _get_by_id("experiences", eid)


def create_experience(data):
    exp = {
        "id": data.get("id", generate_id()),
        "title": data["title"],
        "slug": data["slug"],
        "summary": data.get("summary", ""),
        "content": data.get("content", ""),
        "type": data.get("type", "clinical"),
        "date": data.get("date", ""),
        "location": data.get("location", ""),
        "coverImage": data.get("coverImage", ""),
        "published": data.get("published", False),
        "createdAt": data.get("createdAt", datetime.now().isoformat()),
        "updatedAt": data.get("updatedAt", datetime.now().isoformat()),
    }
    _insert("experiences", exp)
    return exp


def update_experience(eid, data):
    return _update("experiences", eid, data)


def delete_experience(eid):
    return _delete("experiences", eid)


# -- Apps --

def get_apps():
    return _get_all("apps")


def get_app_by_slug(slug):
    return _get_by_slug("apps", slug)


def get_app_by_id(aid):
    return _get_by_id("apps", aid)


def create_app(data):
    app_item = {
        "id": data.get("id", generate_id()),
        "title": data["title"],
        "slug": data["slug"],
        "description": data.get("description", ""),
        "content": data.get("content", ""),
        "platform": data.get("platform", "Web"),
        "techStack": data.get("techStack", ""),
        "appUrl": data.get("appUrl", ""),
        "githubUrl": data.get("githubUrl", ""),
        "coverImage": data.get("coverImage", ""),
        "published": data.get("published", False),
        "createdAt": data.get("createdAt", datetime.now().isoformat()),
        "updatedAt": data.get("updatedAt", datetime.now().isoformat()),
    }
    _insert("apps", app_item)
    return app_item


def update_app(aid, data):
    return _update("apps", aid, data)


def delete_app(aid):
    return _delete("apps", aid)


# -- Users --

def get_users():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM users").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_user_by_email(email):
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM users WHERE email = ?", (email,)
    ).fetchone()
    conn.close()
    return dict(row) if row else None


_init()
