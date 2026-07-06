import os
import bcrypt
import jwt
import json
from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import (
    Flask, render_template, request, redirect, url_for,
    jsonify, make_response, abort
)

import config as cfg
from data_layer import (
    get_blogs, get_blog_by_slug, get_blog_by_id,
    create_blog, update_blog, delete_blog,
    get_research, get_research_by_slug, get_research_by_id,
    create_research, update_research, delete_research,
    get_experiences, get_experience_by_slug, get_experience_by_id,
    create_experience, update_experience, delete_experience,
    get_apps, get_app_by_slug, get_app_by_id,
    create_app, update_app, delete_app,
    get_user_by_email, format_date, slugify, generate_id,
)

app = Flask(__name__)
app.secret_key = cfg.JWT_SECRET
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 86400

# Trust X-Forwarded headers from reverse proxy (cPanel)
from werkzeug.middleware.proxy_fix import ProxyFix
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

SITE_CONFIG = {
    "name": "Dr. Anik Mahmud",
    "title": "Dr. Anik Mahmud - MBBS Student | Medical Blog & Research",
    "description": "Personal website of Anik Mahmud, a 4th year MBBS student at Shaheed Ziaur Rahman Medical College, Bogura. Sharing medical knowledge, research, and clinical experiences.",
    "url": cfg.SITE_URL,
    "ogImage": "/static/images/og-image.jpg",
    "author": "Anik Mahmud",
    "links": {
        "twitter": "https://twitter.com/anikmahmud2003",
        "github": "https://github.com/anikmahmud2003",
        "facebook": "https://www.facebook.com/anik.mahamud.2003",
        "telegram": "https://t.me/anikmahmud_szmc32",
    },
}


def make_token(user):
    payload = {
        "email": user["email"],
        "name": user["name"],
        "role": user["role"],
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
    }
    return jwt.encode(payload, cfg.JWT_SECRET, algorithm="HS256")


def verify_token(token):
    if not token:
        return None
    try:
        return jwt.decode(token, cfg.JWT_SECRET, algorithms=["HS256"])
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None


def get_token_from_request():
    return request.cookies.get(cfg.COOKIE_NAME)


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = get_token_from_request()
        user = verify_token(token)
        if not user:
            return redirect(url_for("admin_login"))
        return f(*args, **kwargs)
    return decorated


def get_current_user():
    token = get_token_from_request()
    return verify_token(token)


# ── Context Processors ──

@app.context_processor
def inject_globals():
    return {
        "site": SITE_CONFIG,
        "current_year": datetime.now().year,
        "format_date": format_date,
    }


# ── Public Routes ──

@app.route("/")
def home():
    all_blogs = get_blogs()
    all_research = get_research()
    all_experiences = get_experiences()
    all_apps = get_apps()
    blogs = [b for b in all_blogs if b["published"]][:3]
    research = [r for r in all_research if r["published"]][:3]
    experiences = [e for e in all_experiences if e["published"]][:3]
    apps = [a for a in all_apps if a["published"]][:3]
    return render_template(
        "index.html",
        blogs=blogs, research=research,
        experiences=experiences, apps=apps,
    )


@app.route("/about")
def about():
    all_apps = get_apps()
    apps = [a for a in all_apps if a["published"]]
    certificates = [
        {"title": "HTML", "issuer": "Sololearn", "date": "2023",
         "credentialUrl": "https://www.sololearn.com/certificates/CT-XXXXXXXXX",
         "imageUrl": "/static/images/html.jpg", "category": "tech"},
        {"title": "CSS", "issuer": "Sololearn", "date": "2023",
         "credentialUrl": "https://www.sololearn.com/certificates/CT-XXXXXXXXX",
         "imageUrl": "/static/images/css.jpg", "category": "tech"},
        {"title": "JavaScript", "issuer": "Sololearn", "date": "2024",
         "credentialUrl": "https://www.sololearn.com/certificates/CT-XXXXXXXXX",
         "imageUrl": "/static/images/js.jpg", "category": "tech"},
        {"title": "Python for Beginners", "issuer": "Sololearn", "date": "2023",
         "credentialUrl": "https://www.sololearn.com/certificates/CT-XXXXXXXXX",
         "imageUrl": "/static/images/python.jpg", "category": "tech"},
        {"title": "C Programming", "issuer": "Sololearn", "date": "2024",
         "credentialUrl": "https://www.sololearn.com/certificates/CT-XXXXXXXXX",
         "imageUrl": "/static/images/c.jpg", "category": "tech"},
        {"title": "Responsive Web Design", "issuer": "Sololearn", "date": "2024",
         "credentialUrl": "https://www.sololearn.com/certificates/CT-XXXXXXXXX",
         "imageUrl": "/static/images/responsive.jpg", "category": "tech"},
    ]
    return render_template("about.html", apps=apps, certificates=certificates)


@app.route("/blog")
def blog_list():
    all_blogs = get_blogs()
    blogs = [b for b in all_blogs if b["published"]]
    return render_template("blog/list.html", blogs=blogs)


@app.route("/blog/<slug>")
def blog_detail(slug):
    blog = get_blog_by_slug(slug)
    if not blog or not blog["published"]:
        abort(404)
    return render_template("blog/detail.html", blog=blog)


@app.route("/research")
def research_list():
    all_research = get_research()
    research = [r for r in all_research if r["published"]]
    return render_template("research/list.html", research=research)


@app.route("/research/<slug>")
def research_detail(slug):
    article = get_research_by_slug(slug)
    if not article or not article["published"]:
        abort(404)
    return render_template("research/detail.html", article=article)


@app.route("/experience")
def experience_list():
    all_experiences = get_experiences()
    experiences = [e for e in all_experiences if e["published"]]
    return render_template("experience/list.html", experiences=experiences)


@app.route("/experience/<slug>")
def experience_detail(slug):
    exp = get_experience_by_slug(slug)
    if not exp or not exp["published"]:
        abort(404)
    return render_template("experience/detail.html", exp=exp)


@app.route("/apps")
def apps_list():
    all_apps = get_apps()
    apps = [a for a in all_apps if a["published"]]
    return render_template("apps/list.html", apps=apps)


@app.route("/apps/<slug>")
def apps_detail(slug):
    app_item = get_app_by_slug(slug)
    if not app_item or not app_item["published"]:
        abort(404)
    return render_template("apps/detail.html", app=app_item)


@app.route("/contact")
def contact():
    return render_template("contact.html")


# ── Auth Routes ──

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    user = get_current_user()
    if user:
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "")
        password = request.form.get("password", "")
        user_data = get_user_by_email(email)
        if not user_data or not bcrypt.checkpw(
            password.encode("utf-8"), user_data["password"].encode("utf-8")
        ):
            return render_template("admin/login.html", error="Invalid email or password")

        token = make_token(user_data)
        resp = make_response(redirect(url_for("admin_dashboard")))
        resp.set_cookie(
            cfg.COOKIE_NAME, token,
            httponly=True, max_age=7 * 24 * 60 * 60,
            samesite="Lax",
        )
        return resp

    return render_template("admin/login.html")


@app.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    email = data.get("email", "")
    password = data.get("password", "")
    user_data = get_user_by_email(email)
    if not user_data or not bcrypt.checkpw(
        password.encode("utf-8"), user_data["password"].encode("utf-8")
    ):
        return jsonify({"error": "Invalid email or password"}), 401

    token = make_token(user_data)
    resp = jsonify({"success": True})
    resp.set_cookie(
        cfg.COOKIE_NAME, token,
        httponly=True, max_age=7 * 24 * 60 * 60,
        samesite="Lax",
    )
    return resp


@app.route("/api/auth/logout", methods=["POST"])
def api_logout():
    resp = make_response(redirect(url_for("admin_login")))
    resp.delete_cookie(cfg.COOKIE_NAME)
    return resp


@app.route("/api/admin/me")
def api_admin_me():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Not authenticated"}), 401
    return jsonify(user)


# ── Admin Routes ──

@app.route("/admin")
@login_required
def admin_dashboard():
    blogs = get_blogs()
    research = get_research()
    experiences = get_experiences()
    apps = get_apps()
    stats = [
        {"label": "Blog Posts", "total": len(blogs),
         "published": sum(1 for b in blogs if b["published"]),
         "link": url_for("admin_blog_list"),
         "color": "text-primary", "bg": "bg-primary/10"},
        {"label": "Research Articles", "total": len(research),
         "published": sum(1 for r in research if r["published"]),
         "link": url_for("admin_research_list"),
         "color": "text-blue-600", "bg": "bg-blue-50"},
        {"label": "Experiences", "total": len(experiences),
         "published": sum(1 for e in experiences if e["published"]),
         "link": url_for("admin_experience_list"),
         "color": "text-green-600", "bg": "bg-green-50"},
        {"label": "Apps & Projects", "total": len(apps),
         "published": sum(1 for a in apps if a["published"]),
         "link": url_for("admin_apps_list"),
         "color": "text-indigo-600", "bg": "bg-indigo-50"},
    ]
    return render_template("admin/dashboard.html", stats=stats)


# -- Admin: Blog --
@app.route("/admin/blog")
@login_required
def admin_blog_list():
    blogs = get_blogs()
    return render_template("admin/blog/list.html", blogs=blogs)


@app.route("/admin/blog/new", methods=["GET", "POST"])
@login_required
def admin_blog_new():
    if request.method == "POST":
        data = request.form
        tags = [t.strip() for t in data.get("tags", "").split(",") if t.strip()]
        blog = {
            "title": data["title"],
            "slug": data["slug"],
            "excerpt": data.get("excerpt", ""),
            "content": data.get("content", ""),
            "category": data.get("category", "General"),
            "tags": tags,
            "published": data.get("published") == "published",
        }
        create_blog(blog)
        return redirect(url_for("admin_blog_list"))
    return render_template("admin/blog/form.html", blog=None, is_editing=False)


@app.route("/admin/blog/<id>/edit", methods=["GET", "POST"])
@login_required
def admin_blog_edit(id):
    blog = get_blog_by_id(id)
    if not blog:
        abort(404)
    if request.method == "POST":
        data = request.form
        tags = [t.strip() for t in data.get("tags", "").split(",") if t.strip()]
        update_data = {
            "title": data["title"],
            "slug": data["slug"],
            "excerpt": data.get("excerpt", ""),
            "content": data.get("content", ""),
            "category": data.get("category", "General"),
            "tags": tags,
            "published": data.get("published") == "published",
            "updatedAt": datetime.now().isoformat(),
        }
        update_blog(id, update_data)
        return redirect(url_for("admin_blog_list"))
    return render_template("admin/blog/form.html", blog=blog, is_editing=True)


# -- Admin: Research --
@app.route("/admin/research")
@login_required
def admin_research_list():
    research = get_research()
    return render_template("admin/research/list.html", research=research)


@app.route("/admin/research/new", methods=["GET", "POST"])
@login_required
def admin_research_new():
    if request.method == "POST":
        data = request.form
        article = {
            "title": data["title"],
            "slug": data["slug"],
            "abstract": data.get("abstract", ""),
            "content": data.get("content", ""),
            "journal": data.get("journal", ""),
            "authors": data.get("authors", ""),
            "publishedDate": data.get("publishedDate", ""),
            "doi": data.get("doi", ""),
            "published": data.get("published") == "published",
        }
        create_research(article)
        return redirect(url_for("admin_research_list"))
    return render_template("admin/research/form.html", article=None, is_editing=False)


@app.route("/admin/research/<id>/edit", methods=["GET", "POST"])
@login_required
def admin_research_edit(id):
    article = get_research_by_id(id)
    if not article:
        abort(404)
    if request.method == "POST":
        data = request.form
        update_data = {
            "title": data["title"],
            "slug": data["slug"],
            "abstract": data.get("abstract", ""),
            "content": data.get("content", ""),
            "journal": data.get("journal", ""),
            "authors": data.get("authors", ""),
            "publishedDate": data.get("publishedDate", ""),
            "doi": data.get("doi", ""),
            "published": data.get("published") == "published",
            "updatedAt": datetime.now().isoformat(),
        }
        update_research(id, update_data)
        return redirect(url_for("admin_research_list"))
    return render_template("admin/research/form.html", article=article, is_editing=True)


# -- Admin: Experience --
@app.route("/admin/experience")
@login_required
def admin_experience_list():
    experiences = get_experiences()
    return render_template("admin/experience/list.html", experiences=experiences)


@app.route("/admin/experience/new", methods=["GET", "POST"])
@login_required
def admin_experience_new():
    if request.method == "POST":
        data = request.form
        exp = {
            "title": data["title"],
            "slug": data["slug"],
            "summary": data.get("summary", ""),
            "content": data.get("content", ""),
            "type": data.get("type", "clinical"),
            "date": data.get("date", ""),
            "location": data.get("location", ""),
            "published": data.get("published") == "published",
        }
        create_experience(exp)
        return redirect(url_for("admin_experience_list"))
    return render_template("admin/experience/form.html", exp=None, is_editing=False)


@app.route("/admin/experience/<id>/edit", methods=["GET", "POST"])
@login_required
def admin_experience_edit(id):
    exp = get_experience_by_id(id)
    if not exp:
        abort(404)
    if request.method == "POST":
        data = request.form
        update_data = {
            "title": data["title"],
            "slug": data["slug"],
            "summary": data.get("summary", ""),
            "content": data.get("content", ""),
            "type": data.get("type", "clinical"),
            "date": data.get("date", ""),
            "location": data.get("location", ""),
            "published": data.get("published") == "published",
            "updatedAt": datetime.now().isoformat(),
        }
        update_experience(id, update_data)
        return redirect(url_for("admin_experience_list"))
    return render_template("admin/experience/form.html", exp=exp, is_editing=True)


# -- Admin: Apps --
@app.route("/admin/apps")
@login_required
def admin_apps_list():
    apps = get_apps()
    return render_template("admin/apps/list.html", apps=apps)


@app.route("/admin/apps/new", methods=["GET", "POST"])
@login_required
def admin_apps_new():
    if request.method == "POST":
        data = request.form
        app_item = {
            "title": data["title"],
            "slug": data["slug"],
            "description": data.get("description", ""),
            "content": data.get("content", ""),
            "platform": data.get("platform", "Web"),
            "techStack": data.get("techStack", ""),
            "appUrl": data.get("appUrl", ""),
            "githubUrl": data.get("githubUrl", ""),
            "published": data.get("published") == "published",
        }
        create_app(app_item)
        return redirect(url_for("admin_apps_list"))
    return render_template("admin/apps/form.html", app_item=None, is_editing=False)


@app.route("/admin/apps/<id>/edit", methods=["GET", "POST"])
@login_required
def admin_apps_edit(id):
    app_item = get_app_by_id(id)
    if not app_item:
        abort(404)
    if request.method == "POST":
        data = request.form
        update_data = {
            "title": data["title"],
            "slug": data["slug"],
            "description": data.get("description", ""),
            "content": data.get("content", ""),
            "platform": data.get("platform", "Web"),
            "techStack": data.get("techStack", ""),
            "appUrl": data.get("appUrl", ""),
            "githubUrl": data.get("githubUrl", ""),
            "published": data.get("published") == "published",
            "updatedAt": datetime.now().isoformat(),
        }
        update_app(id, update_data)
        return redirect(url_for("admin_apps_list"))
    return render_template("admin/apps/form.html", app_item=app_item, is_editing=True)


# ── API Routes ──

@app.route("/api/blog", methods=["GET"])
def api_blog_list():
    all_blogs = get_blogs()
    blogs = [b for b in all_blogs if b["published"]]
    return jsonify(blogs)


@app.route("/api/blog", methods=["POST"])
def api_blog_create():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    now = datetime.now().isoformat()
    blog = {
        "id": generate_id(),
        **data,
        "createdAt": now,
        "updatedAt": now,
    }
    create_blog(blog)
    return jsonify(blog), 201


@app.route("/api/blog/<id>", methods=["PUT"])
def api_blog_update(id):
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    existing = get_blog_by_id(id)
    if not existing:
        return jsonify({"error": "Not found"}), 404
    data = request.get_json(silent=True) or {}
    data["updatedAt"] = datetime.now().isoformat()
    updated = update_blog(id, data)
    return jsonify(updated)


@app.route("/api/blog/<id>", methods=["DELETE"])
def api_blog_delete(id):
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    existing = get_blog_by_id(id)
    if not existing:
        return jsonify({"error": "Not found"}), 404
    delete_blog(id)
    return jsonify({"success": True})


@app.route("/api/research", methods=["GET"])
def api_research_list():
    all_research = get_research()
    items = [r for r in all_research if r["published"]]
    return jsonify(items)


@app.route("/api/research", methods=["POST"])
def api_research_create():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    now = datetime.now().isoformat()
    article = {"id": generate_id(), **data, "createdAt": now, "updatedAt": now}
    create_research(article)
    return jsonify(article), 201


@app.route("/api/research/<id>", methods=["PUT"])
def api_research_update(id):
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    existing = get_research_by_id(id)
    if not existing:
        return jsonify({"error": "Not found"}), 404
    data = request.get_json(silent=True) or {}
    data["updatedAt"] = datetime.now().isoformat()
    updated = update_research(id, data)
    return jsonify(updated)


@app.route("/api/research/<id>", methods=["DELETE"])
def api_research_delete(id):
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    existing = get_research_by_id(id)
    if not existing:
        return jsonify({"error": "Not found"}), 404
    delete_research(id)
    return jsonify({"success": True})


@app.route("/api/experience", methods=["GET"])
def api_experience_list():
    all_experiences = get_experiences()
    items = [e for e in all_experiences if e["published"]]
    return jsonify(items)


@app.route("/api/experience", methods=["POST"])
def api_experience_create():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    now = datetime.now().isoformat()
    exp = {"id": generate_id(), **data, "createdAt": now, "updatedAt": now}
    create_experience(exp)
    return jsonify(exp), 201


@app.route("/api/experience/<id>", methods=["PUT"])
def api_experience_update(id):
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    existing = get_experience_by_id(id)
    if not existing:
        return jsonify({"error": "Not found"}), 404
    data = request.get_json(silent=True) or {}
    data["updatedAt"] = datetime.now().isoformat()
    updated = update_experience(id, data)
    return jsonify(updated)


@app.route("/api/experience/<id>", methods=["DELETE"])
def api_experience_delete(id):
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    existing = get_experience_by_id(id)
    if not existing:
        return jsonify({"error": "Not found"}), 404
    delete_experience(id)
    return jsonify({"success": True})


@app.route("/api/apps", methods=["GET"])
def api_apps_list():
    all_apps = get_apps()
    items = [a for a in all_apps if a["published"]]
    return jsonify(items)


@app.route("/api/apps", methods=["POST"])
def api_apps_create():
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    data = request.get_json(silent=True) or {}
    now = datetime.now().isoformat()
    app_item = {"id": generate_id(), **data, "createdAt": now, "updatedAt": now}
    create_app(app_item)
    return jsonify(app_item), 201


@app.route("/api/apps/<id>", methods=["PUT"])
def api_apps_update(id):
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    existing = get_app_by_id(id)
    if not existing:
        return jsonify({"error": "Not found"}), 404
    data = request.get_json(silent=True) or {}
    data["updatedAt"] = datetime.now().isoformat()
    updated = update_app(id, data)
    return jsonify(updated)


@app.route("/api/apps/<id>", methods=["DELETE"])
def api_apps_delete(id):
    user = get_current_user()
    if not user:
        return jsonify({"error": "Unauthorized"}), 401
    existing = get_app_by_id(id)
    if not existing:
        return jsonify({"error": "Not found"}), 404
    delete_app(id)
    return jsonify({"success": True})


# ── Admin Delete Routes (POST forms) ──

@app.route("/admin/blog/<id>/delete", methods=["POST"])
@login_required
def admin_blog_delete(id):
    existing = get_blog_by_id(id)
    if not existing:
        abort(404)
    delete_blog(id)
    return redirect(url_for("admin_blog_list"))


@app.route("/admin/research/<id>/delete", methods=["POST"])
@login_required
def admin_research_delete(id):
    existing = get_research_by_id(id)
    if not existing:
        abort(404)
    delete_research(id)
    return redirect(url_for("admin_research_list"))


@app.route("/admin/experience/<id>/delete", methods=["POST"])
@login_required
def admin_experience_delete(id):
    existing = get_experience_by_id(id)
    if not existing:
        abort(404)
    delete_experience(id)
    return redirect(url_for("admin_experience_list"))


@app.route("/admin/apps/<id>/delete", methods=["POST"])
@login_required
def admin_apps_delete(id):
    existing = get_app_by_id(id)
    if not existing:
        abort(404)
    delete_app(id)
    return redirect(url_for("admin_apps_list"))


# ── Error Handlers ──

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


# ── Run ──
if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_ENV") != "production"
    app.run(host="0.0.0.0", port=port, debug=debug)
