import json
import os
import re
from datetime import datetime

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def _load_json(filename):
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return json.load(f)


def _save_json(filename, data):
    path = os.path.join(DATA_DIR, filename)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def _map_row(row):
    result = {}
    for key, value in row.items():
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
    return _rows_to_list(_load_json("blog.json"))


def get_blog_by_slug(slug):
    for b in get_blogs():
        if b["slug"] == slug:
            return b
    return None


def get_blog_by_id(blog_id):
    for b in get_blogs():
        if b["id"] == blog_id:
            return b
    return None


def create_blog(data):
    blogs = _load_json("blog.json")
    blog = {
        "id": data.get("id", generate_id()),
        "title": data["title"],
        "slug": data["slug"],
        "excerpt": data.get("excerpt", ""),
        "content": data.get("content", ""),
        "category": data.get("category", "General"),
        "tags": json.dumps(data.get("tags", [])),
        "coverImage": data.get("coverImage", ""),
        "published": 1 if data.get("published") else 0,
        "createdAt": data.get("createdAt", datetime.now().isoformat()),
        "updatedAt": data.get("updatedAt", datetime.now().isoformat()),
    }
    blogs.insert(0, blog)
    _save_json("blog.json", blogs)
    return _map_row(blog)


def update_blog(blog_id, data):
    blogs = _load_json("blog.json")
    for i, b in enumerate(blogs):
        if b["id"] == blog_id:
            for key, value in data.items():
                if key == "id":
                    continue
                db_key = re.sub(r"([A-Z])", lambda m: "_" + m.group(1).lower(), key)
                if key == "tags":
                    blogs[i][db_key] = json.dumps(value or [])
                elif key == "published":
                    blogs[i][db_key] = 1 if value else 0
                elif key == "updatedAt":
                    blogs[i]["updated_at"] = value
                else:
                    if db_key.startswith("_"):
                        db_key = db_key[1:]
                    blogs[i][db_key] = value
            _save_json("blog.json", blogs)
            return _map_row(blogs[i])
    return None


def delete_blog(blog_id):
    blogs = _load_json("blog.json")
    blogs = [b for b in blogs if b["id"] != blog_id]
    _save_json("blog.json", blogs)
    return True


# -- Research --
def get_research():
    return _rows_to_list(_load_json("research.json"))


def get_research_by_slug(slug):
    for r in get_research():
        if r["slug"] == slug:
            return r
    return None


def get_research_by_id(rid):
    for r in get_research():
        if r["id"] == rid:
            return r
    return None


def create_research(data):
    items = _load_json("research.json")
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
        "published": 1 if data.get("published") else 0,
        "createdAt": data.get("createdAt", datetime.now().isoformat()),
        "updatedAt": data.get("updatedAt", datetime.now().isoformat()),
    }
    items.insert(0, article)
    _save_json("research.json", items)
    return _map_row(article)


def update_research(rid, data):
    items = _load_json("research.json")
    for i, r in enumerate(items):
        if r["id"] == rid:
            for key, value in data.items():
                if key == "id":
                    continue
                db_key = re.sub(r"([A-Z])", lambda m: "_" + m.group(1).lower(), key)
                if key == "published":
                    items[i][db_key] = 1 if value else 0
                else:
                    if db_key.startswith("_"):
                        db_key = db_key[1:]
                    items[i][db_key] = value
            _save_json("research.json", items)
            return _map_row(items[i])
    return None


def delete_research(rid):
    items = _load_json("research.json")
    items = [r for r in items if r["id"] != rid]
    _save_json("research.json", items)
    return True


# -- Experience --
def get_experiences():
    return _rows_to_list(_load_json("experience.json"))


def get_experience_by_slug(slug):
    for e in get_experiences():
        if e["slug"] == slug:
            return e
    return None


def get_experience_by_id(eid):
    for e in get_experiences():
        if e["id"] == eid:
            return e
    return None


def create_experience(data):
    items = _load_json("experience.json")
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
        "published": 1 if data.get("published") else 0,
        "createdAt": data.get("createdAt", datetime.now().isoformat()),
        "updatedAt": data.get("updatedAt", datetime.now().isoformat()),
    }
    items.insert(0, exp)
    _save_json("experience.json", items)
    return _map_row(exp)


def update_experience(eid, data):
    items = _load_json("experience.json")
    for i, e in enumerate(items):
        if e["id"] == eid:
            for key, value in data.items():
                if key == "id":
                    continue
                db_key = re.sub(r"([A-Z])", lambda m: "_" + m.group(1).lower(), key)
                if key == "published":
                    items[i][db_key] = 1 if value else 0
                else:
                    if db_key.startswith("_"):
                        db_key = db_key[1:]
                    items[i][db_key] = value
            _save_json("experience.json", items)
            return _map_row(items[i])
    return None


def delete_experience(eid):
    items = _load_json("experience.json")
    items = [e for e in items if e["id"] != eid]
    _save_json("experience.json", items)
    return True


# -- Apps --
def get_apps():
    return _rows_to_list(_load_json("apps.json"))


def get_app_by_slug(slug):
    for a in get_apps():
        if a["slug"] == slug:
            return a
    return None


def get_app_by_id(aid):
    for a in get_apps():
        if a["id"] == aid:
            return a
    return None


def create_app(data):
    items = _load_json("apps.json")
    app = {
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
        "published": 1 if data.get("published") else 0,
        "createdAt": data.get("createdAt", datetime.now().isoformat()),
        "updatedAt": data.get("updatedAt", datetime.now().isoformat()),
    }
    items.insert(0, app)
    _save_json("apps.json", items)
    return _map_row(app)


def update_app(aid, data):
    items = _load_json("apps.json")
    for i, a in enumerate(items):
        if a["id"] == aid:
            for key, value in data.items():
                if key == "id":
                    continue
                db_key = re.sub(r"([A-Z])", lambda m: "_" + m.group(1).lower(), key)
                if key == "published":
                    items[i][db_key] = 1 if value else 0
                else:
                    if db_key.startswith("_"):
                        db_key = db_key[1:]
                    items[i][db_key] = value
            _save_json("apps.json", items)
            return _map_row(items[i])
    return None


def delete_app(aid):
    items = _load_json("apps.json")
    items = [a for a in items if a["id"] != aid]
    _save_json("apps.json", items)
    return True


# -- Users --
def get_users():
    return _load_json("users.json")


def get_user_by_email(email):
    for u in get_users():
        if u["email"] == email:
            return u
    return None
