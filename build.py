#!/usr/bin/env python3
import json, os, shutil, re, hashlib
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
STATIC_SRC = BASE_DIR / "static"
OUTPUT_DIR = BASE_DIR
NOW = datetime.now()
YEAR = NOW.year

def load_json(path):
    with open(path, encoding="utf-8") as f: return json.load(f)

def save(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, str):
        with open(path, "w", encoding="utf-8") as f: f.write(content)
    else:
        path.write_bytes(content)

def fmt_date(d):
    if not d: return ""
    try: return datetime.fromisoformat(d.replace("Z", "+00:00")).strftime("%B %d, %Y")
    except:
        try: return datetime.strptime(d, "%Y-%m-%d").strftime("%B %d, %Y")
        except: return d

def fmt_date_iso(d):
    if not d: return ""
    try: d_clean = d.replace("Z", "+00:00")
    except: d_clean = d
    try: return datetime.fromisoformat(d_clean).strftime("%Y-%m-%d")
    except:
        try: return datetime.strptime(d, "%Y-%m-%d").strftime("%Y-%m-%d")
        except: return d

def esc(s):
    if s is None: return ""
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#39;"))

SITE = load_json(BASE_DIR / "site-config.json")

def rel(p, depth):
    """Convert absolute path like /about.html to relative based on depth (0=root, 1=subdir)"""
    if p == "/" or p == "":
        return "index.html" if depth == 0 else "../index.html"
    p = p.lstrip("/")
    if depth == 0: return p
    return "../" + p

def page_content(slug, body, depth=0, lang="en", **kw):
    def r(p):
        return rel(p, depth)
    nav_links = "".join(f'        <a href="{r(link["href"])}" class="px-4 py-2 rounded-lg text-sm font-medium transition-colors text-gray-600 hover:text-primary hover:bg-gray-50">{link["label"]}</a>\n' for link in SITE["navLinks"])
    nav_mobile = "".join(f'      <a href="{r(link["href"])}" onclick="document.getElementById(\'mobile-menu\').classList.add(\'hidden\')" class="block px-4 py-2 rounded-lg text-sm font-medium text-gray-600 hover:text-primary hover:bg-gray-50">{link["label"]}</a>\n' for link in SITE["navLinks"])
    nav = (NAVBAR.replace("__HOME__", r("/"))
                 .replace("__NAV_LINKS__", nav_links)
                 .replace("__NAV_LINKS_MOBILE__", nav_mobile))
    footer = (FOOTER.replace("__SITE_NAME__", esc(SITE['name']))
                    .replace("__SITE_DESC__", esc(SITE['description']))
                    .replace("__ABOUT__", r("/about.html"))
                    .replace("__BLOG__", r("/blog/index.html"))
                    .replace("__RESEARCH__", r("/research/index.html"))
                    .replace("__EXPERIENCE__", r("/experience/index.html"))
                    .replace("__APPS__", r("/apps/index.html"))
                    .replace("__CONTACT__", r("/contact.html"))
                    .replace("__FACEBOOK__", esc(SITE['links']['facebook']))
                    .replace("__GITHUB__", esc(SITE['links']['github']))
                    .replace("__TELEGRAM__", esc(SITE['links']['telegram']))
                    .replace("__YEAR__", str(YEAR)))
    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>{head(slug, depth, lang=lang, **kw)}</head>
<body style="overflow-x:hidden">{nav}<main class="min-h-screen" style="overflow-x:hidden">{body}</main>{footer}</body>
</html>"""

def head(slug, depth=0, lang="en", title=None, desc=None, og_title=None, og_desc=None, og_image=None,
         canonical=None, article=None, breadcrumbs=None):
    url = SITE["url"]
    t = title or SITE["title"]
    d = desc or SITE["description"]
    ot = og_title or t
    od = og_desc or d
    oi = og_image or SITE.get("ogImage", "/static/images/my-image.jpg")
    if oi and not oi.startswith("http"): oi = url + oi
    can = canonical or f"{url}/{slug}" if slug != "index" else url
    img_dim = SITE.get("ogImageWidth", 1200), SITE.get("ogImageHeight", 630)

    # Language-aware locale mapping
    og_locale = {"bn": "bn_BD", "en": "en_US", "hi": "hi_IN", "ar": "ar_SA"}.get(lang, "en_US")
    alt_hreflang = {"bn": "bn", "en": "en", "hi": "hi", "ar": "ar"}.get(lang, "en")

    # breadcrumb ld+json
    bc_json = ""
    if breadcrumbs:
        bc = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": []}
        for i, crumb in enumerate(breadcrumbs):
            bc["itemListElement"].append({"@type": "ListItem", "position": i+1, "name": crumb["name"], "item": crumb.get("item", url)})
        bc_json = f'<script type="application/ld+json">{json.dumps(bc, ensure_ascii=False)}</script>'

    # person ld+json
    same_as = [SITE["links"]["facebook"], SITE["links"]["github"], SITE["links"]["telegram"]]
    schema_person = json.dumps({
        "@context": "https://schema.org",
        "@type": "Person",
        "name": SITE["author"],
        "givenName": "Anik",
        "familyName": "Mahmud",
        "email": SITE["email"],
        "image": f"{url}/static/images/my-image.jpg",
        "affiliation": {"@type": "CollegeOrUniversity", "name": SITE["affiliation"],
                        "address": {"@type": "PostalAddress", "addressLocality": "Bogura", "addressCountry": "BD"}},
        "jobTitle": SITE["jobTitle"],
        "url": url,
        "sameAs": same_as,
        "knowsAbout": ["Medicine", "Healthcare", "Medical Research", "Web Development"],
    }, ensure_ascii=False)

    # article ld+json / software app ld+json
    article_json = ""
    schema_extra = ""
    if article:
        a = article
        if "platform" in a and a.get("platform"):
            art = {
                "@context": "https://schema.org",
                "@type": "SoftwareApplication",
                "name": a["title"],
                "description": a.get("description", ""),
                "applicationCategory": "HealthApplication",
                "operatingSystem": a.get("platform", "Web"),
                "author": {"@type": "Person", "name": SITE["author"]},
                "datePublished": fmt_date_iso(a.get("createdAt", "")),
                "dateModified": fmt_date_iso(a.get("updatedAt", "") or a.get("createdAt", "")),
            }
            if a.get("appUrl"): art["url"] = a["appUrl"]
            if a.get("downloadUrl"): art["downloadUrl"] = a["downloadUrl"]
            article_json = f"""<script type="application/ld+json">{json.dumps(art, ensure_ascii=False)}</script>"""
        else:
            art = {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": a["title"],
                "description": a.get("excerpt") or a.get("abstract") or a.get("summary") or a.get("description", ""),
                "author": {"@type": "Person", "name": SITE["author"], "url": url},
                "datePublished": fmt_date_iso(a.get("createdAt") or a.get("publishedDate") or a.get("date", "")),
                "dateModified": fmt_date_iso(a.get("updatedAt") or a.get("createdAt") or ""),
                "image": f"{url}/static/images/my-image.jpg",
                "publisher": {"@type": "Person", "name": SITE["author"]},
                "mainEntityOfPage": can,
                "inLanguage": a.get("lang", lang),
                "isPartOf": {"@type": "WebSite", "name": SITE["name"], "url": url},
            }
            if a.get("tags"):
                art["keywords"] = ", ".join(a["tags"])
            if a.get("articleBody"):
                art["articleBody"] = a["articleBody"]
            art["speakable"] = {
                "@type": "SpeakableSpecification",
                "cssSelector": ["h1", ".prose h2"]
            }
            article_json = f"""<script type="application/ld+json">{json.dumps(art, ensure_ascii=False)}</script>"""

    # website schema with search
    ws = json.dumps({
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE["name"],
        "url": url,
        "potentialAction": {
            "@type": "SearchAction",
            "target": {"@type": "EntryPoint", "urlTemplate": f"{url}/search?q={{search_term_string}}"},
            "query-input": "required name=search_term_string"
        }
    }, ensure_ascii=False)

    extra_meta = ""
    if article:
        a = article
        pub_date = fmt_date_iso(a.get("createdAt") or a.get("publishedDate") or a.get("date", ""))
        mod_date = fmt_date_iso(a.get("updatedAt") or "")
        extra_meta += f'\n  <meta property="article:published_time" content="{pub_date}" />'
        if mod_date:
            extra_meta += f'\n  <meta property="article:modified_time" content="{mod_date}" />'
        extra_meta += f'\n  <meta property="article:author" content="{esc(SITE["author"])}" />'
        if a.get("category"): extra_meta += f'\n  <meta property="article:section" content="{esc(a["category"])}" />'
        for tag in a.get("tags", []):
            extra_meta += f'\n  <meta property="article:tag" content="{esc(tag)}" />'
        extra_meta += f'\n  <meta property="og:article:published_time" content="{pub_date}" />'
        if mod_date:
            extra_meta += f'\n  <meta property="og:article:modified_time" content="{mod_date}" />'
        extra_meta += f'\n  <meta property="og:article:author" content="{esc(SITE["author"])}" />'
        if a.get("category"):
            extra_meta += f'\n  <meta property="og:article:section" content="{esc(a["category"])}" />'
        word_count = len(a.get("content", "").split()) if a.get("content") else 0
        if word_count > 0:
            extra_meta += f'\n  <meta property="og:article:word_count" content="{word_count}" />'

    kws = SITE.get("keywords", "")
    if article:
        kws += ", " + ", ".join(a.get("tags", []))

    # ImageObject ld+json
    img_schema = json.dumps({
        "@context": "https://schema.org",
        "@type": "ImageObject",
        "url": f"{url}/static/images/my-image.jpg",
        "contentUrl": f"{url}/static/images/my-image.jpg",
        "name": "Anik Mahmud - MBBS Student at SZMC, Bogura & Naogaon",
        "description": "Anik Mahmud, a top MBBS student at Shaheed Ziaur Rahman Medical College, Bogura. Also serving the Naogaon community.",
        "representativeOfPage": True,
        "thumbnailUrl": f"{url}/static/images/my-image.jpg",
        "width": 1200,
        "height": 1200,
        "caption": "Anik Mahmud - Best Medical Student in Bogura & Naogaon, Bangladesh"
    }, ensure_ascii=False)

    # LocalBusiness ld+json for Bogura
    lb_bogura = json.dumps({
        "@context": "https://schema.org",
        "@type": "LocalBusiness",
        "name": "Anik Mahmud",
        "description": "Top MBBS student at Shaheed Ziaur Rahman Medical College, Bogura",
        "url": url,
        "image": f"{url}/static/images/my-image.jpg",
        "telephone": "",
        "email": SITE["email"],
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Bogura",
            "addressRegion": "Rajshahi",
            "addressCountry": "BD"
        },
        "sameAs": same_as,
        "areaServed": ["Bogura", "Naogaon", "Rajshahi", "Bangladesh"]
    }, ensure_ascii=False)

    return f"""  <meta charset="UTF-8" />
  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate" />
  <meta http-equiv="Pragma" content="no-cache" />
  <meta http-equiv="Expires" content="0" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(t)}</title>
  <meta name="description" content="{esc(d)}" />
  <meta name="keywords" content="{esc(kws)}" />
  <meta name="author" content="{esc(SITE['author'])}" />
  <meta name="geo.region" content="BD-5" />
  <meta name="geo.placename" content="Bogura, Bangladesh" />
  <meta name="geo.position" content="24.8466;89.3733" />
  <meta name="ICBM" content="24.8466, 89.3733" />
  <meta name="geo.region.naogaon" content="BD-5" />
  <meta name="geo.placename.naogaon" content="Naogaon, Bangladesh" />
  <meta name="geo.position.naogaon" content="24.8047;88.9417" />
  <meta name="ICBM.naogaon" content="24.8047, 88.9417" />
  <link rel="canonical" href="{esc(can)}" />
  <link rel="alternate" href="{esc(can)}" hreflang="{alt_hreflang}" />
  <link rel="alternate" href="{esc(can)}" hreflang="x-default" />
  <meta property="og:type" content="{'article' if article else 'website'}" />
  <meta property="og:locale" content="{og_locale}" />
  <meta property="og:url" content="{esc(can)}" />
  <meta property="og:site_name" content="{esc(SITE['name'])}" />
  <meta property="og:title" content="{esc(ot)}" />
  <meta property="og:description" content="{esc(od)}" />
  <meta property="og:image" content="{esc(oi)}" />
  <meta property="og:image:width" content="{img_dim[0]}" />
  <meta property="og:image:height" content="{img_dim[1]}" />
  <meta property="og:image:alt" content="{esc(ot)}" />
  <meta property="profile:first_name" content="Anik" />
  <meta property="profile:last_name" content="Mahmud" />
  <meta property="profile:username" content="anikmahmud2003" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:site" content="@anikmahmud2003" />
  <meta name="twitter:creator" content="@anikmahmud2003" />
  <meta name="twitter:title" content="{esc(ot)}" />
  <meta name="twitter:description" content="{esc(od)}" />
  <meta name="twitter:image" content="{esc(oi)}" />
  <meta name="twitter:image:alt" content="{esc(ot)}" />
  <meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large, max-video-preview:-1" />
  <meta name="googlebot" content="index, follow, max-video-preview:-1, max-image-preview:large, max-snippet:-1" />
  <meta name="google-site-verification" content="{esc(SITE['googleVerification'])}" />
  {extra_meta.strip()}
  <script src="https://cdn.tailwindcss.com"></script>
  <script>tailwind.config={{theme:{{extend:{{colors:{{primary:{{DEFAULT:'#0f766e',dark:'#0d5e56',light:'#14b8a6'}},secondary:'#1e293b',accent:'#f59e0b'}}}}}}}}</script>
  <style>
    body{{background:white;color:#1e293b;-webkit-font-smoothing:antialiased;margin:0;}}
    .prose{{max-width:65ch;line-height:1.625;}}
    .prose h2{{font-size:1.5rem;font-weight:700;color:#0f766e;margin-top:2rem;margin-bottom:1rem;}}
    .prose h3{{font-size:1.25rem;font-weight:600;color:#1e293b;margin-top:1.5rem;margin-bottom:0.75rem;}}
    .prose p{{margin-bottom:1rem;color:#374151;}}
    .prose ul{{list-style:disc;padding-left:1.5rem;margin-bottom:1rem;color:#374151;}}
    .prose ol{{list-style:decimal;padding-left:1.5rem;margin-bottom:1rem;color:#374151;}}
    .prose li{{margin-bottom:.25rem;}}
    .prose strong{{font-weight:600;color:#1e293b;}}
    .prose blockquote{{border-left:4px solid #0f766e;padding-left:1rem;font-style:italic;color:#4b5563;margin:1rem 0;}}
    input:focus,textarea:focus,select:focus{{outline:none;--tw-ring-color:#0f766e;box-shadow:0 0 0 2px #0f766e;}}
    @keyframes fadeIn{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:translateY(0)}}}}
    .animate-fade-in{{animation:fadeIn .5s ease-out forwards}}
    .line-clamp-2{{overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:2}}
    .line-clamp-3{{overflow:hidden;display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:3}}
    .prose{{overflow-wrap:break-word;word-wrap:break-word;min-width:0}}
    .prose img{{max-width:100%;height:auto}}
    .prose table{{display:block;overflow-x:auto;-webkit-overflow-scrolling:touch;max-width:100%}}
    .prose pre{{overflow-x:auto;-webkit-overflow-scrolling:touch;max-width:100%}}
    @media(max-width:640px){{.prose{{padding:0}}.prose h2{{font-size:1.3rem}}.prose h3{{font-size:1.1rem}}.prose p,.prose li{{font-size:0.95rem}}}}
  </style>
  <script type="application/ld+json">{ws}</script>
  <script type="application/ld+json">{schema_person}</script>
  <script type="application/ld+json">{img_schema}</script>
  <script type="application/ld+json">{lb_bogura}</script>
  {article_json}
  {bc_json}"""

NAVBAR = """<nav class="bg-white shadow-sm border-b border-gray-100 sticky top-0 z-50">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
    <div class="flex justify-between h-16">
      <div class="flex items-center">
        <a href="__HOME__" class="text-xl font-bold" style="color:#0f766e;">Anik Mahmud</a>
      </div>
      <div class="hidden md:flex items-center space-x-1">
__NAV_LINKS__      </div>
      <div class="md:hidden flex items-center">
        <button onclick="document.getElementById('mobile-menu').classList.toggle('hidden')" class="p-2 rounded-lg text-gray-600 hover:text-primary hover:bg-gray-50" aria-label="Toggle menu">
          <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16"/></svg>
        </button>
      </div>
    </div>
  </div>
  <div id="mobile-menu" class="md:hidden hidden border-t border-gray-100 bg-white">
    <div class="px-4 py-3 space-y-1">
__NAV_LINKS_MOBILE__    </div>
  </div>
</nav>"""

FOOTER = """<footer class="bg-secondary text-gray-300" style="background-color:#1e293b;">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
    <div class="grid md:grid-cols-3 gap-8">
      <div>
        <h3 class="text-white text-lg font-semibold mb-4">__SITE_NAME__</h3>
        <p class="text-sm leading-relaxed">__SITE_DESC__</p>
      </div>
      <div>
        <h3 class="text-white text-lg font-semibold mb-4">Quick Links</h3>
        <ul class="space-y-2 text-sm">
          <li><a href="__ABOUT__" class="hover:text-white transition-colors">About Me</a></li>
          <li><a href="__BLOG__" class="hover:text-white transition-colors">Blog</a></li>
          <li><a href="__RESEARCH__" class="hover:text-white transition-colors">Research</a></li>
          <li><a href="__EXPERIENCE__" class="hover:text-white transition-colors">Experience</a></li>
          <li><a href="__APPS__" class="hover:text-white transition-colors">Apps</a></li>
          <li><a href="__CONTACT__" class="hover:text-white transition-colors">Contact</a></li>
        </ul>
      </div>
      <div>
        <h3 class="text-white text-lg font-semibold mb-4">Connect</h3>
        <ul class="space-y-2 text-sm">
          <li><a href="__FACEBOOK__" target="_blank" rel="noopener noreferrer" class="hover:text-white transition-colors">Facebook</a></li>
          <li><a href="__GITHUB__" target="_blank" rel="noopener noreferrer" class="hover:text-white transition-colors">GitHub</a></li>
          <li><a href="__TELEGRAM__" target="_blank" rel="noopener noreferrer" class="hover:text-white transition-colors">Telegram</a></li>
        </ul>
      </div>
    </div>
    <div class="border-t border-gray-700 mt-8 pt-8 text-center text-sm">
      <p>&copy; __YEAR__ __SITE_NAME__. All rights reserved.</p>
    </div>
  </div>
</footer>"""

def pagify(slug, content, depth=0, lang="en", **kw):
    return page_content(slug, content, depth=depth, lang=lang, **kw)

def gen_clean_url(slug, content, lang="en", **kw):
    """Generate both flat .html and directory index.html for clean URL support.
    This makes /about resolve to about/index.html on GitHub Pages."""
    save(OUTPUT_DIR / f"{slug}.html", pagify(f"{slug}.html", content, depth=0, lang=lang, **kw))
    dir_path = OUTPUT_DIR / slug
    dir_path.mkdir(parents=True, exist_ok=True)
    save(dir_path / "index.html", pagify(f"{slug}/index.html", content, depth=1, lang=lang, **kw))

# ---- Card helpers ----

def img_tag(src, alt, cls=""):
    return f'<img src="{esc(src)}" alt="{esc(alt)}" class="{cls}" loading="lazy" />'

def card_blog(b, link_prefix="blog/"):
    tags = "".join(f'<span class="text-xs text-gray-500 bg-gray-100 px-2 py-0.5 rounded">#{esc(t)}</span>' for t in b["tags"][:3])
    link = f'{link_prefix}{esc(b["slug"])}.html'
    return f"""<article class="bg-white rounded-xl border border-gray-200 overflow-hidden hover:shadow-lg transition-shadow">
  <div class="p-6">
    <div class="flex items-center gap-2 mb-3">
      <span class="text-xs font-medium text-primary bg-primary/10 px-2.5 py-1 rounded-full">{esc(b["category"])}</span>
      <span class="text-xs text-gray-400">{fmt_date(b.get("createdAt",""))}</span>
    </div>
    <a href="{link}"><h3 class="text-lg font-semibold text-secondary mb-2 hover:text-primary transition-colors line-clamp-2">{esc(b["title"])}</h3></a>
    <p class="text-sm text-gray-600 mb-4 line-clamp-3">{esc(b.get("excerpt",""))}</p>
    <div class="flex flex-wrap gap-1.5 mb-4">{tags}</div>
    <a href="{link}" class="text-sm font-medium text-primary hover:text-primary-dark transition-colors">Read More &rarr;</a>
  </div>
</article>"""

def card_research(r, link_prefix="research/"):
    jrnl = f'<p class="text-xs text-gray-500 mb-2"><span class="font-medium">Journal:</span> {esc(r.get("journal",""))}</p>' if r.get("journal") else ""
    link = f'{link_prefix}{esc(r["slug"])}.html'
    return f"""<article class="bg-white rounded-xl border border-gray-200 overflow-hidden hover:shadow-lg transition-shadow">
  <div class="p-6">
    <div class="flex items-center gap-2 mb-3">
      <span class="text-xs font-medium text-blue-600 bg-blue-50 px-2.5 py-1 rounded-full">Research</span>
      <span class="text-xs text-gray-400">{fmt_date(r.get("publishedDate",""))}</span>
    </div>
    <a href="{link}"><h3 class="text-lg font-semibold text-secondary mb-2 hover:text-primary transition-colors line-clamp-2">{esc(r["title"])}</h3></a>
    {jrnl}
    <p class="text-sm text-gray-600 mb-4 line-clamp-3">{esc(r.get("abstract",""))}</p>
    <a href="{link}" class="text-sm font-medium text-primary hover:text-primary-dark transition-colors">Read Full Article &rarr;</a>
  </div>
</article>"""

def card_experience(e, link_prefix="experience/"):
    tc = {"clinical":"bg-green-50 text-green-600","academic":"bg-purple-50 text-purple-600","personal":"bg-orange-50 text-orange-600"}.get(e.get("type",""),"bg-gray-50 text-gray-600")
    tl = {"clinical":"Clinical","academic":"Academic","personal":"Personal"}.get(e.get("type",""),e.get("type","Other"))
    loc = f'<p class="text-xs text-gray-500 mb-2"><span class="font-medium">Location:</span> {esc(e.get("location",""))}</p>' if e.get("location") else ""
    link = f'{link_prefix}{esc(e["slug"])}.html'
    return f"""<article class="bg-white rounded-xl border border-gray-200 overflow-hidden hover:shadow-lg transition-shadow">
  <div class="p-6">
    <div class="flex items-center gap-2 mb-3">
      <span class="text-xs font-medium px-2.5 py-1 rounded-full {tc}">{tl}</span>
      <span class="text-xs text-gray-400">{fmt_date(e.get("date",""))}</span>
    </div>
    <a href="{link}"><h3 class="text-lg font-semibold text-secondary mb-2 hover:text-primary transition-colors line-clamp-2">{esc(e["title"])}</h3></a>
    {loc}
    <p class="text-sm text-gray-600 mb-4 line-clamp-3">{esc(e.get("summary",""))}</p>
    <a href="{link}" class="text-sm font-medium text-primary hover:text-primary-dark transition-colors">Read Full Story &rarr;</a>
  </div>
</article>"""

def card_app(a, link_prefix="apps/"):
    tech = f'<p class="text-xs text-gray-400 mb-4"><span class="font-medium">Tech:</span> {esc(a.get("techStack",""))}</p>' if a.get("techStack") else ""
    link = f'{link_prefix}{esc(a["slug"])}.html'
    lnk = f'<a href="{link}" class="inline-flex items-center px-3 py-1.5 bg-gray-100 text-gray-700 text-xs font-medium rounded-lg hover:bg-gray-200 transition-colors">Details &rarr;</a>'
    if a.get("appUrl"): lnk += f'\n      <a href="{esc(a["appUrl"])}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center px-3 py-1.5 bg-gradient-to-r from-blue-500 to-blue-600 text-white text-xs font-medium rounded-lg hover:from-blue-600 hover:to-blue-700 transition-all shadow-sm">Live Demo &rarr;</a>'
    if a.get("downloadUrl"): lnk += f'\n      <a href="{esc(a["downloadUrl"])}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center px-3 py-1.5 bg-gradient-to-r from-green-500 to-emerald-600 text-white text-xs font-medium rounded-lg hover:from-green-600 hover:to-emerald-700 transition-all shadow-sm">Download &rarr;</a>'
    if a.get("githubUrl"): lnk += f'\n      <a href="{esc(a["githubUrl"])}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center px-3 py-1.5 border border-gray-300 text-gray-600 text-xs font-medium rounded-lg hover:bg-gray-50 transition-colors">Source Code &rarr;</a>'
    return f"""<article class="bg-white rounded-xl border border-gray-200 overflow-hidden hover:shadow-lg transition-shadow">
  <div class="p-6">
    <div class="flex items-center gap-2 mb-3">
      <span class="text-xs font-medium text-indigo-600 bg-indigo-50 px-2.5 py-1 rounded-full">{esc(a.get("platform","Web"))}</span>
    </div>
    <a href="{link}"><h3 class="text-lg font-semibold text-secondary mb-2 hover:text-primary transition-colors">{esc(a["title"])}</h3></a>
    <p class="text-sm text-gray-600 mb-3 line-clamp-3">{esc(a.get("description",""))}</p>
    {tech}
    <div class="flex flex-wrap gap-3">{lnk}</div>
  </div>
</article>"""

def gen_section(title, desc, items, card_fn, view_all_link, bg=False, link_prefix="blog/"):
    cards = "".join(card_fn(i, link_prefix) for i in items) if items else '<p class="text-center text-gray-500 py-8">No items yet.</p>'
    bg_cls = "bg-gray-50" if bg else ""
    return f"""<section class="{bg_cls}">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
    <div class="text-center mb-12">
      <h2 class="text-3xl font-bold text-secondary mb-4">{esc(title)}</h2>
      <p class="text-gray-600 max-w-2xl mx-auto">{esc(desc)}</p>
    </div>
    <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6">{cards}</div>
    <div class="text-center mt-8">
      <a href="{view_all_link}" class="inline-flex items-center text-primary font-medium hover:text-primary-dark">View All &rarr;</a>
    </div>
  </div>
</section>"""
def build_site():
    # Remove only generated files (not the whole project)
    for f in ["index.html", "about.html", "contact.html", "404.html", "sitemap.xml", "robots.txt"]:
        p = OUTPUT_DIR / f
        if p.exists(): p.unlink()
    for d in ["blog", "research", "experience", "apps"]:
        p = OUTPUT_DIR / d
        if p.exists(): shutil.rmtree(p)

    blogs_raw = load_json(DATA_DIR / "blog.json")
    research_raw = load_json(DATA_DIR / "research.json")
    experiences_raw = load_json(DATA_DIR / "experience.json")
    apps_raw = load_json(DATA_DIR / "apps.json")

    blogs = [b for b in blogs_raw if b.get("published")]
    research = [r for r in research_raw if r.get("published")]
    experiences = [e for e in experiences_raw if e.get("published")]
    apps = [a for a in apps_raw if a.get("published")]

    # ── INDEX ──
    hero = f"""<section class="bg-gradient-to-br from-primary via-primary-dark to-secondary text-white" style="background:linear-gradient(135deg,#0f766e,#0d5e56,#1e293b);">
  <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-20 md:py-28">
    <div class="max-w-3xl">
      <h1 class="text-4xl md:text-5xl lg:text-6xl font-bold mb-6 leading-tight">Anik Mahmud</h1>
      <p class="text-xl md:text-2xl text-primary-light mb-2 font-medium" style="color:#14b8a6;">4th Year MBBS Student</p>
      <p class="text-lg text-gray-200 mb-4">Shaheed Ziaur Rahman Medical College, Bogura & Naogaon</p>
      <p class="text-base text-gray-300 mb-8 leading-relaxed max-w-2xl">Medical student passionate about medical science and technology. Building software to improve healthcare while studying at Shaheed Ziaur Rahman Medical College (SZMC), Bogura. Serving the Bogura and Naogaon communities with passion.</p>
      <div class="flex flex-wrap gap-4">
        <a href="about.html" class="inline-flex items-center px-6 py-3 bg-white text-primary font-semibold rounded-lg hover:bg-gray-100 transition-colors">About Me</a>
        <a href="blog/index.html" class="inline-flex items-center px-6 py-3 border-2 border-white/30 text-white font-semibold rounded-lg hover:bg-white/10 transition-colors">Read My Blog</a>
      </div>
    </div>
  </div>
</section>"""

    sections = ""
    if blogs: sections += gen_section("Latest Blog Posts", "Medical apps, technology insights, and updates from my journey at Shaheed Ziaur Rahman Medical College", blogs[:3], card_blog, "blog/index.html", link_prefix="blog/")
    if research: sections += gen_section("Research & Publications", "My contributions to medical research", research[:3], card_research, "research/index.html", bg=True, link_prefix="research/")
    if experiences: sections += gen_section("Clinical Experiences", "Real stories from clinical rotations", experiences[:3], card_experience, "experience/index.html", link_prefix="experience/")
    if apps: sections += gen_section("Apps & Projects", "Software applications I have built alongside my medical studies to improve healthcare delivery", apps[:3], card_app, "apps/index.html", bg=True, link_prefix="apps/")

    save(OUTPUT_DIR / "index.html", pagify("index", hero + sections,
        title=f"Anik Mahmud - MBBS Student at SZMC | Medical Blog & Healthcare Apps",
        desc="Anik Mahmud, a 4th year MBBS student at Shaheed Ziaur Rahman Medical College, Bogura. Recognized as one of the best medical students in Bangladesh, serving the Bogura and Naogaon communities. Medical blog, healthcare apps, and clinical insights."))
    print("  ✓ index.html")

    # ── ABOUT ──
    certs = ""
    for c in SITE.get("certificates", []):
        img = img_tag(c.get("imageUrl",""), f"{c['title']} certificate - {c['issuer']}", "w-16 h-16 rounded-lg object-cover flex-shrink-0 border border-gray-100")
        cred = f'<a href="{esc(c["credentialUrl"])}" target="_blank" rel="noopener noreferrer" class="text-sm text-primary hover:underline mt-2 inline-block">View Credential &rarr;</a>' if c.get("credentialUrl") else ""
        cat_badge = "Technology" if c.get("category")=="tech" else "Medical"
        certs += f"""<div class="border border-gray-200 rounded-xl p-5">
  <div class="flex items-start gap-4">{img}
    <div class="flex-1 min-w-0">
      <div class="flex items-start justify-between gap-2">
        <div><h3 class="font-semibold text-secondary">{esc(c["title"])}</h3><p class="text-sm text-gray-500">{esc(c["issuer"])} &middot; {c["date"]}</p></div>
        <span class="text-xs text-blue-600 bg-blue-50 px-2 py-1 rounded-full whitespace-nowrap flex-shrink-0">{cat_badge}</span>
      </div>{cred}
    </div>
  </div>
</div>"""

    apps_about = "".join(f'<a href="apps/{esc(a["slug"])}.html" class="border border-gray-200 rounded-xl p-5 hover:shadow-md transition-shadow"><h3 class="font-semibold text-secondary mb-1">{esc(a["title"])}</h3><p class="text-sm text-gray-500">{esc(a.get("description",""))}</p><span class="text-xs text-indigo-600 mt-2 inline-block">{esc(a.get("platform",""))}</span></a>' for a in apps)

    about_body = f"""<div class="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
  <h1 class="text-4xl font-bold text-secondary mb-8">About Anik Mahmud</h1>
  <div class="grid md:grid-cols-3 gap-8 mb-12">
    <div class="md:col-span-1">
      <div class="rounded-xl overflow-hidden aspect-square">{img_tag("static/images/my-image.jpg", "Anik Mahmud - Best MBBS Student in Bogura & Naogaon at Shaheed Ziaur Rahman Medical College", "w-full h-full object-cover")}</div>
      <div class="mt-4 text-center">
        <h2 class="text-xl font-semibold text-secondary">{esc(SITE['author'])}</h2>
        <p class="text-primary font-medium">4th Year MBBS Student</p>
        <p class="text-sm text-gray-500">{esc(SITE['affiliation'])}, Bogura & Naogaon</p>
        <div class="mt-4 flex justify-center gap-3">
          <a href="{esc(SITE['links']['facebook'])}" target="_blank" rel="noopener noreferrer" class="text-sm text-primary hover:underline">Facebook</a>
          <a href="{esc(SITE['links']['github'])}" target="_blank" rel="noopener noreferrer" class="text-sm text-primary hover:underline">GitHub</a>
          <a href="{esc(SITE['links']['telegram'])}" target="_blank" rel="noopener noreferrer" class="text-sm text-primary hover:underline">Telegram</a>
        </div>
        <p class="text-xs text-gray-400 mt-2">Email: {esc(SITE['email'])}</p>
      </div>
    </div>
    <div class="md:col-span-2 prose max-w-none">
      <h2>Who Is Anik Mahmud?</h2>
      <p>I am <strong>Anik Mahmud</strong>, a 4th-year MBBS student at <strong>Shaheed Ziaur Rahman Medical College (SZMC), Bogura</strong>, Bangladesh. I am deeply passionate about medicine and technology, and I believe in the power of combining these two fields to create meaningful impact in healthcare. My goal is to become a skilled physician who leverages technology to improve patient care in Bangladesh.</p>
      <h2>Medical Journey at SZMC</h2>
      <p>My journey in medicine began with a dream to serve humanity through healthcare. Currently in my 4th year of MBBS at Shaheed Ziaur Rahman Medical College, Bogura, I have developed a strong foundation in clinical sciences, patient care, and medical ethics. I am particularly interested in Internal Medicine and Cardiology. The rigorous training at SZMC Hospital has given me invaluable hands-on clinical experience.</p>
      <h2>Technology & Software Development</h2>
      <p>Alongside my medical studies, I am an enthusiastic software developer. I have built several applications using modern web technologies including Django, Flask, and React. I believe that technology can revolutionize healthcare delivery in Bangladesh. I have created patient management systems, medical tracking applications, and this very website to document my journey.</p>
      <h2>Current Activities</h2>
      <ul>
        <li><strong>Medical Student</strong> at SZMC, Bogura (4th Year MBBS)</li>
        <li><strong>Software Developer</strong> building healthcare applications</li>
        <li><strong>Medical Blogger</strong> sharing knowledge through my medical blog</li>
        <li><strong>Researcher</strong> focusing on tropical diseases and clinical medicine in Bangladesh</li>
        <li><strong>Content Creator</strong> documenting clinical experiences to help fellow medical students</li>
      </ul>
      <h2>Mission & Vision</h2>
      <p>I aim to become a compassionate, skilled physician who leverages technology to improve patient care. This website is my digital space where I share my journey, knowledge, and projects as a medical student in Bangladesh. My long-term vision is to bridge the gap between medicine and technology, contributing to better healthcare outcomes for the people of Bangladesh.</p>
    </div>
  </div>
  {f'<section class="mb-12"><h2 class="text-2xl font-bold text-secondary mb-6">Apps & Projects by Anik Mahmud</h2><div class="grid md:grid-cols-2 gap-4">{apps_about}</div></section>' if apps else ""}
  {f'<section class="mb-12"><h2 class="text-2xl font-bold text-secondary mb-6">Certifications</h2><div class="grid md:grid-cols-2 gap-4">{certs}</div></section>' if certs else ""}
  <section class="bg-gradient-to-br from-gray-50 to-gray-100 rounded-xl p-8">
    <h2 class="text-2xl font-bold text-secondary mb-4">Connect with Anik Mahmud</h2>
    <p class="text-gray-600 mb-6">I am always open to collaboration, mentorship, or just a friendly chat. Reach out to me on any of these platforms:</p>
    <div class="flex flex-wrap gap-4">
      <a href="{esc(SITE['links']['facebook'])}" target="_blank" rel="noopener noreferrer" class="px-5 py-2.5 bg-blue-600 text-white text-sm font-medium rounded-lg hover:bg-blue-700 transition-colors">Facebook</a>
      <a href="{esc(SITE['links']['github'])}" target="_blank" rel="noopener noreferrer" class="px-5 py-2.5 bg-gray-800 text-white text-sm font-medium rounded-lg hover:bg-gray-900 transition-colors">GitHub</a>
      <a href="{esc(SITE['links']['telegram'])}" target="_blank" rel="noopener noreferrer" class="px-5 py-2.5 bg-blue-500 text-white text-sm font-medium rounded-lg hover:bg-blue-600 transition-colors">Telegram Channel</a>
      <a href="contact.html" class="px-5 py-2.5 border border-gray-300 text-gray-700 text-sm font-medium rounded-lg hover:bg-white transition-colors">Send Email</a>
    </div>
  </section>
</div>"""
    bc_about = [{"name": "Home", "item": SITE["url"]}, {"name": "About Anik Mahmud", "item": f'{SITE["url"]}/about/'}]
    about_title = "About Anik Mahmud - MBBS Student at SZMC, Bogura & Naogaon, Bangladesh"
    about_desc = "Learn about Anik Mahmud, a 4th year MBBS student at Shaheed Ziaur Rahman Medical College, Bogura. Medical student, software developer, and healthcare app creator passionate about digital health in Bangladesh. Serving the Bogura and Naogaon communities."
    about_og_title = "About Anik Mahmud - Medical Student & App Developer | Bogura & Naogaon"
    about_og_desc = "Learn about Anik Mahmud, MBBS student at SZMC, Bogura, Bangladesh, and creator of healthcare apps."
    gen_clean_url("about", about_body,
        title=about_title, desc=about_desc,
        og_title=about_og_title, og_desc=about_og_desc, breadcrumbs=bc_about)
    print("  ✓ about.html & about/index.html")

    # ── CONTACT ──
    contact_body = f"""<div class="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
  <div class="text-center mb-12">
    <h1 class="text-4xl font-bold text-secondary mb-4">Contact Anik Mahmud</h1>
    <p class="text-gray-600 max-w-2xl mx-auto">Have a question about medicine, want to collaborate on a healthcare project, or just want to say hello? Feel free to reach out!</p>
  </div>
  <div class="grid md:grid-cols-2 gap-12">
    <div>
      <h2 class="text-2xl font-semibold text-secondary mb-6">Contact Information</h2>
      <div class="space-y-4">
        <div class="flex items-start gap-3">
          <div class="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center flex-shrink-0 mt-1"><svg class="w-5 h-5" style="color:#0f766e;" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"/></svg></div>
          <div><p class="font-medium text-secondary">Email</p><a href="mailto:{esc(SITE['email'])}" class="text-primary hover:underline text-sm">{esc(SITE['email'])}</a></div>
        </div>
        <div class="flex items-start gap-3">
          <div class="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center flex-shrink-0 mt-1"><svg class="w-5 h-5" style="color:#0f766e;" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"/><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"/></svg></div>
          <div><p class="font-medium text-secondary">Location</p><p class="text-sm text-gray-600">{esc(SITE['location'])}</p></div>
        </div>
        <div class="flex items-start gap-3">
          <div class="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center flex-shrink-0 mt-1"><svg class="w-5 h-5" style="color:#0f766e;" fill="currentColor" viewBox="0 0 24 24"><path d="M22 12c0-5.523-4.477-10-10-10S2 6.477 2 12c0 4.991 3.657 9.128 8.438 9.878v-6.987h-2.54V12h2.54V9.797c0-2.506 1.492-3.89 3.777-3.89 1.094 0 2.238.195 2.238.195v2.46h-1.26c-1.243 0-1.63.771-1.63 1.562V12h2.773l-.443 2.89h-2.33v6.988C18.343 21.128 22 16.991 22 12z"/></svg></div>
          <div><p class="font-medium text-secondary">Facebook</p><a href="{esc(SITE['links']['facebook'])}" target="_blank" rel="noopener noreferrer" class="text-primary hover:underline text-sm">Anik Mahmud</a></div>
        </div>
        <div class="flex items-start gap-3">
          <div class="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center flex-shrink-0 mt-1"><svg class="w-5 h-5" style="color:#0f766e;" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z"/></svg></div>
          <div><p class="font-medium text-secondary">Telegram</p><a href="{esc(SITE['links']['telegram'])}" target="_blank" rel="noopener noreferrer" class="text-primary hover:underline text-sm">@anikmahmud_szmc32</a></div>
        </div>
      </div>
    </div>
    <div>
      <h2 class="text-2xl font-semibold text-secondary mb-6">Send a Message</h2>
      <form action="https://formsubmit.co/{esc(SITE['email'])}" method="POST" class="space-y-4">
        <input type="hidden" name="_subject" value="Contact from Anik Mahmud Website" />
        <input type="hidden" name="_captcha" value="false" />
        <input type="hidden" name="_next" value="{esc(SITE['url'])}/contact.html?success=true" />
        <div><label for="name" class="block text-sm font-medium text-gray-700 mb-1">Your Name</label><input type="text" name="name" id="name" required class="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary" placeholder="Your name" /></div>
        <div><label for="email" class="block text-sm font-medium text-gray-700 mb-1">Your Email</label><input type="email" name="email" id="email" required class="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary" placeholder="your@email.com" /></div>
        <div><label for="message" class="block text-sm font-medium text-gray-700 mb-1">Your Message</label><textarea name="message" id="message" rows="5" required class="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-primary resize-none" placeholder="Write your message here..."></textarea></div>
        <button type="submit" class="w-full px-6 py-3 bg-primary text-white font-medium rounded-lg hover:bg-primary-dark transition-colors">Send Message</button>
      </form>
    </div>
  </div>
</div>"""
    bc_contact = [{"name": "Home", "item": SITE["url"]}, {"name": "Contact Anik Mahmud", "item": f'{SITE["url"]}/contact/'}]
    gen_clean_url("contact", contact_body,
        title=f"Contact Anik Mahmud - Medical Student SZMC | Bogura & Naogaon Bangladesh",
        desc="Contact Anik Mahmud, a MBBS student at Shaheed Ziaur Rahman Medical College, Bogura. Reach out for collaboration on healthcare projects, medical apps, or any inquiries.",
        og_title="Contact Anik Mahmud",
        og_desc="Get in touch with Anik Mahmud for collaboration or inquiries.", breadcrumbs=bc_contact)
    print("  ✓ contact.html & contact/index.html")

    # ── 404 ──
    save(OUTPUT_DIR / "404.html", pagify("404.html",
        """<div class="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-16 text-center">
  <h1 class="text-6xl font-bold text-secondary mb-4">404</h1>
  <p class="text-xl text-gray-600 mb-8">Page not found - Anik Mahmud</p>
  <p class="text-gray-500 mb-8">Looking for Anik Mahmud? Visit the homepage to learn more about Anik Mahmud, MBBS student at SZMC.</p>
  <a href="index.html" class="inline-flex items-center px-6 py-3 bg-primary text-white font-medium rounded-lg hover:bg-primary-dark transition-colors">Go Home</a>
</div>""",
        title="404 Not Found - Anik Mahmud | MBBS Student at SZMC, Bogura & Naogaon",
        desc="Page not found. Visit Anik Mahmud, a MBBS student at SZMC Bogura, to learn about healthcare apps and medical insights. Serving Bogura and Naogaon."))
    print("  ✓ 404.html")

    # ── BLOG ──
    blog_dir = OUTPUT_DIR / "blog"
    blog_list = "".join(card_blog(b, "") for b in blogs) if blogs else '<div class="text-center py-20"><p class="text-gray-500 text-lg">No blog posts published yet.</p><p class="text-gray-400 text-sm mt-2">Check back soon for new content from Anik Mahmud!</p></div>'
    save(blog_dir / "index.html", pagify("blog/index.html",
        f"""<div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
  <div class="text-center mb-12">
    <h1 class="text-4xl font-bold text-secondary mb-4">Medical Blog by Anik Mahmud</h1>
    <p class="text-gray-600 max-w-2xl mx-auto">Medical insights, study tips, and clinical reflections from my journey as an MBBS student at Shaheed Ziaur Rahman Medical College, Bogura</p>
  </div>
  <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6">{blog_list}</div>
</div>""", depth=1,
        title=f"Medical Blog - Anik Mahmud | SZMC Medical Student Bogura",
        desc="Read the medical blog by Anik Mahmud, a MBBS student at Shaheed Ziaur Rahman Medical College, Bogura. Insights on healthcare technology, medical apps, and clinical experiences in Bangladesh.",
        og_title="Medical Blog by Anik Mahmud",
        og_desc="Medical insights from Anik Mahmud, MBBS student at SZMC, Bogura."))
    print(f"  ✓ blog/index.html")

    for b in blogs:
        tags_html = "".join(f'<span class="text-xs text-gray-500 bg-gray-100 px-2.5 py-1 rounded">#{esc(t)}</span>' for t in b.get("tags",[]))
        body = f"""<article class="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
  <a href="index.html" class="inline-flex items-center text-sm text-gray-500 hover:text-primary mb-8">&larr; Back to Blog</a>
  <header class="mb-8">
    <div class="flex items-center gap-3 mb-4">
      <span class="text-sm font-medium text-primary bg-primary/10 px-3 py-1 rounded-full">{esc(b["category"])}</span>
      <span class="text-sm text-gray-400">{fmt_date(b.get("createdAt",""))}</span>
    </div>
    <h1 class="text-3xl md:text-4xl font-bold text-secondary leading-tight">{esc(b["title"])}</h1>
    <div class="flex flex-wrap gap-2 mt-4">{tags_html}</div>
  </header>
  <div class="prose max-w-none">{b["content"]}</div>
  <div class="border-t border-gray-200 mt-12 pt-8">
    <a href="index.html" class="text-primary hover:text-primary-dark font-medium">&larr; Back to all posts</a>
  </div>
</article>"""
        desc = b.get("excerpt", "")
        t = f'{b["title"]} - Anik Mahmud | Medical Blog'
        bc_blog = [{"name": "Home", "item": SITE["url"]}, {"name": "Blog", "item": f'{SITE["url"]}/blog/index.html'}, {"name": b["title"], "item": f'{SITE["url"]}/blog/{b["slug"]}.html'}]
        b_lang = b.get("lang", "en")
        save(blog_dir / f"{b['slug']}.html", pagify(f"blog/{b['slug']}.html", body, depth=1, lang=b_lang,
            title=t, desc=desc, og_title=b["title"], og_desc=desc,
            breadcrumbs=bc_blog, article=b))
        print(f"  ✓ blog/{b['slug']}.html")

    # ── RESEARCH ──
    res_dir = OUTPUT_DIR / "research"
    res_list = "".join(card_research(r, "") for r in research) if research else '<div class="text-center py-20"><p class="text-gray-500 text-lg">No research articles published yet.</p><p class="text-gray-400 text-sm mt-2">Check back soon!</p></div>'
    save(res_dir / "index.html", pagify("research/index.html",
        f"""<div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
  <div class="text-center mb-12">
    <h1 class="text-4xl font-bold text-secondary mb-4">Research & Publications by Anik Mahmud</h1>
    <p class="text-gray-600 max-w-2xl mx-auto">Medical research work, publications, and academic contributions in the field of tropical diseases and clinical medicine in Bangladesh</p>
  </div>
  <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6">{res_list}</div>
</div>""", depth=1,
        title=f"Research & Publications - Anik Mahmud | Medical Research Bangladesh",
        desc="Medical research by Anik Mahmud, MBBS student. Explore articles on tropical diseases in Bangladesh, clinical medicine, and healthcare research.",
        og_title="Research - Anik Mahmud",
        og_desc="Medical research by Anik Mahmud on tropical diseases."))
    print(f"  ✓ research/index.html")

    for r in research:
        authors = f'<p class="text-sm text-gray-500 mt-3"><span class="font-medium">Authors:</span> {esc(r.get("authors",""))}</p>' if r.get("authors") else ""
        journal = f'<p class="text-sm text-gray-500 mt-1"><span class="font-medium">Journal:</span> {esc(r.get("journal",""))}</p>' if r.get("journal") else ""
        doi = f'<p class="text-sm text-gray-500 mt-1"><span class="font-medium">DOI:</span> {esc(r.get("doi",""))}</p>' if r.get("doi") else ""
        body = f"""<article class="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
  <a href="index.html" class="inline-flex items-center text-sm text-gray-500 hover:text-primary mb-8">&larr; Back to Research</a>
  <header class="mb-8">
    <div class="flex items-center gap-3 mb-4">
      <span class="text-sm font-medium text-blue-600 bg-blue-50 px-3 py-1 rounded-full">Research Article</span>
      <span class="text-sm text-gray-400">{fmt_date(r.get("publishedDate",""))}</span>
    </div>
    <h1 class="text-3xl md:text-4xl font-bold text-secondary leading-tight">{esc(r["title"])}</h1>
    {authors}{journal}{doi}
  </header>
  <div class="bg-gray-50 border-l-4 border-primary p-4 mb-8 rounded-r-lg">
    <p class="text-sm font-medium text-secondary mb-1">Abstract</p>
    <p class="text-sm text-gray-700 italic">{esc(r.get("abstract",""))}</p>
  </div>
  <div class="prose max-w-none">{r["content"]}</div>
  <div class="border-t border-gray-200 mt-12 pt-8">
    <a href="index.html" class="text-primary hover:text-primary-dark font-medium">&larr; Back to all research</a>
  </div>
</article>"""
        desc = r.get("abstract", "")
        save(res_dir / f"{r['slug']}.html", pagify(f"research/{r['slug']}.html", body,
            title=f'{r["title"]} - Anik Mahmud | Research', desc=desc, depth=1,
            og_title=r["title"], og_desc=desc, article=r))
        print(f"  ✓ research/{r['slug']}.html")

    # ── EXPERIENCE ──
    exp_dir = OUTPUT_DIR / "experience"
    exp_list = "".join(card_experience(e, "") for e in experiences) if experiences else '<div class="text-center py-20"><p class="text-gray-500 text-lg">No experiences shared yet.</p><p class="text-gray-400 text-sm mt-2">Check back soon!</p></div>'
    save(exp_dir / "index.html", pagify("experience/index.html",
        f"""<div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
  <div class="text-center mb-12">
    <h1 class="text-4xl font-bold text-secondary mb-4">Clinical Experiences by Anik Mahmud</h1>
    <p class="text-gray-600 max-w-2xl mx-auto">Clinical stories, reflections, and lessons from rotations at Shaheed Ziaur Rahman Medical College Hospital, Bogura</p>
  </div>
  <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6">{exp_list}</div>
</div>""", depth=1,
        title=f"Clinical Experiences - Anik Mahmud | MBBS Student at SZMC",
        desc="Clinical experiences of Anik Mahmud during MBBS at Shaheed Ziaur Rahman Medical College. Stories from hospital rotations and medical training in Bogura, Bangladesh.",
        og_title="Clinical Experiences - Anik Mahmud",
        og_desc="Clinical experiences from an MBBS student at SZMC."))
    print(f"  ✓ experience/index.html")

    for e in experiences:
        tl = {"clinical":"Clinical","academic":"Academic","personal":"Personal"}.get(e.get("type",""),e.get("type","Other"))
        loc = f'<span class="text-sm text-gray-400">{esc(e.get("location",""))}</span>' if e.get("location") else ""
        body = f"""<article class="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
  <a href="index.html" class="inline-flex items-center text-sm text-gray-500 hover:text-primary mb-8">&larr; Back to Experiences</a>
  <header class="mb-8">
    <div class="flex items-center gap-3 mb-4">
      <span class="text-sm font-medium text-green-600 bg-green-50 px-3 py-1 rounded-full capitalize">{tl}</span>
      <span class="text-sm text-gray-400">{fmt_date(e.get("date",""))}</span>
      {loc}
    </div>
    <h1 class="text-3xl md:text-4xl font-bold text-secondary leading-tight">{esc(e["title"])}</h1>
  </header>
  <div class="bg-gray-50 border-l-4 border-primary p-4 mb-8 rounded-r-lg">
    <p class="text-sm text-gray-700 italic">{esc(e.get("summary",""))}</p>
  </div>
  <div class="prose max-w-none">{e["content"]}</div>
  <div class="border-t border-gray-200 mt-12 pt-8">
    <a href="index.html" class="text-primary hover:text-primary-dark font-medium">&larr; Back to all experiences</a>
  </div>
</article>"""
        desc = e.get("summary", "")
        save(exp_dir / f"{e['slug']}.html", pagify(f"experience/{e['slug']}.html", body, depth=1,
            title=f'{e["title"]} - Anik Mahmud | Clinical Experience', desc=desc,
            og_title=e["title"], og_desc=desc, article=e))
        print(f"  ✓ experience/{e['slug']}.html")

    # ── APPS ──
    apps_dir = OUTPUT_DIR / "apps"
    apps_list = "".join(card_app(a, "") for a in apps) if apps else '<div class="text-center py-20"><p class="text-gray-500 text-lg">No projects published yet.</p><p class="text-gray-400 text-sm mt-2">Check back soon!</p></div>'
    save(apps_dir / "index.html", pagify("apps/index.html",
        f"""<div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
  <div class="text-center mb-12">
    <h1 class="text-4xl font-bold text-secondary mb-4">Apps & Projects by Anik Mahmud</h1>
    <p class="text-gray-600 max-w-2xl mx-auto">Software applications and projects built alongside medical studies at Shaheed Ziaur Rahman Medical College</p>
  </div>
  <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6">{apps_list}</div>
  <div class="mt-12 bg-gray-50 rounded-xl p-8 text-center">
    <h2 class="text-xl font-semibold text-secondary mb-2">Have a project idea?</h2>
    <p class="text-gray-600 mb-4">I am always open to collaboration on healthcare technology projects</p>
    <a href="../contact.html" class="inline-flex items-center px-6 py-3 bg-primary text-white font-medium rounded-lg hover:bg-primary-dark transition-colors">Let's Work Together</a>
  </div>
</div>""", depth=1,
        title=f"Healthcare Apps by Anik Mahmud - Medical Software Bangladesh",
        desc="Medical software and healthcare apps developed by Anik Mahmud. Including Med-Dx Rx Android app for diagnosis and prescriptions, and Medical Dx Rx web app for medical record management.",
        og_title="Healthcare Apps - Anik Mahmud",
        og_desc="Medical apps built by Anik Mahmud for healthcare professionals in Bangladesh."))
    print(f"  ✓ apps/index.html")

    for a in apps:
        btn_demo = f'<a href="{esc(a["appUrl"])}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center px-5 py-2.5 bg-gradient-to-r from-blue-500 to-blue-600 text-white text-sm font-semibold rounded-lg hover:from-blue-600 hover:to-blue-700 transition-all shadow-md">Live Demo &rarr;</a>' if a.get("appUrl") else ""
        btn_down = f'<a href="{esc(a["downloadUrl"])}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center px-5 py-2.5 bg-gradient-to-r from-green-500 to-emerald-600 text-white text-sm font-semibold rounded-lg hover:from-green-600 hover:to-emerald-700 transition-all shadow-md">Download &rarr;</a>' if a.get("downloadUrl") else ""
        btn_code = f'<a href="{esc(a["githubUrl"])}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center px-5 py-2.5 border-2 border-gray-300 text-gray-700 text-sm font-semibold rounded-lg hover:bg-gray-50 transition-colors">View Source Code &rarr;</a>' if a.get("githubUrl") else ""
        body = f"""<article class="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
  <a href="index.html" class="inline-flex items-center text-sm text-gray-500 hover:text-primary mb-8">&larr; Back to Apps</a>
  <header class="mb-8">
    <div class="flex items-center gap-3 mb-4">
      <span class="text-sm font-medium text-indigo-600 bg-indigo-50 px-3 py-1 rounded-full">{esc(a.get("platform","Web"))}</span>
    </div>
    <h1 class="text-3xl md:text-4xl font-bold text-secondary leading-tight">{esc(a["title"])}</h1>
    <p class="text-sm text-gray-500 mt-3"><span class="font-medium">Tech Stack:</span> {esc(a.get("techStack",""))}</p>
  </header>
  <div class="flex flex-wrap gap-3 mb-8">{btn_demo}{btn_down}{btn_code}</div>
  <div class="prose max-w-none">{a["content"]}</div>
  <div class="border-t border-gray-200 mt-12 pt-8">
    <a href="index.html" class="text-primary hover:text-primary-dark font-medium">&larr; Back to all apps</a>
  </div>
</article>"""
        desc = a.get("description", "")
        bc = [{"name": "Home", "item": SITE["url"]}, {"name": "Apps", "item": f'{SITE["url"]}/apps/index.html'}, {"name": a["title"], "item": f'{SITE["url"]}/apps/{a["slug"]}.html'}]
        save(apps_dir / f"{a['slug']}.html", pagify(f"apps/{a['slug']}.html", body, depth=1,
            title=f'{a["title"]} - Anik Mahmud | Healthcare App', desc=desc,
            og_title=a["title"], og_desc=desc, breadcrumbs=bc, article=a))
        print(f"  ✓ apps/{a['slug']}.html")

    # ── Sitemap ──
    today = NOW.strftime("%Y-%m-%d")
    urls = [("/", today), ("/about/", today), ("/about.html", today),
            ("/contact/", today), ("/contact.html", today),
            ("/blog/index.html", today), ("/research/index.html", today),
            ("/experience/index.html", today), ("/apps/index.html", today)]
    for b in blogs:
        lm = fmt_date_iso(b.get("updatedAt","")) or today
        urls.append((f"/blog/{b['slug']}.html", lm))
    for r in research:
        lm = fmt_date_iso(r.get("updatedAt","")) or today
        urls.append((f"/research/{r['slug']}.html", lm))
    for e in experiences:
        lm = fmt_date_iso(e.get("updatedAt","")) or today
        urls.append((f"/experience/{e['slug']}.html", lm))
    for a in apps:
        lm = fmt_date_iso(a.get("updatedAt","")) or today
        urls.append((f"/apps/{a['slug']}.html", lm))

    sitemap = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for path, lastmod in urls:
        sitemap += f"""  <url>
    <loc>{SITE['url']}{path}</loc>
    <lastmod>{lastmod}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.9</priority>
  </url>
"""
    sitemap += "</urlset>\n"
    save(OUTPUT_DIR / "sitemap.xml", sitemap)
    print("  ✓ sitemap.xml")

    # ── Robots.txt ──
    save(OUTPUT_DIR / "robots.txt", f"""User-agent: *
Allow: /
Sitemap: {SITE['url']}/sitemap.xml
""")
    print("  ✓ robots.txt")

    # ── Copy Static (skip if in-place) ──
    if STATIC_SRC.exists() and STATIC_SRC.resolve() != (OUTPUT_DIR / "static").resolve():
        dst = OUTPUT_DIR / "static"
        if dst.exists(): shutil.rmtree(dst)
        shutil.copytree(STATIC_SRC, dst)
        print("  ✓ static/")

    print(f"\n✓ Build complete! Generated {len(list(OUTPUT_DIR.rglob('*.html')))} HTML pages.")
    print(f"  Output: {OUTPUT_DIR}")

if __name__ == "__main__":
    build_site()
