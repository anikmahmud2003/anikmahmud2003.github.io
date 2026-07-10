# Dr. Anik Mahmud - Personal Website

Fully static, SEO-optimized personal website for Dr. Anik Mahmud, 4th year MBBS student at Shaheed Ziaur Rahman Medical College, Bogura.

## Structure
```
index.html              # Home page
about.html              # About me
contact.html            # Contact form
404.html                # 404 error page
blog/
  index.html            # Blog listing
  post-title.html       # Individual blog posts
research/
  index.html            # Research listing
  post-title.html       # Individual research articles
experience/
  index.html            # Experience listing
  post-title.html       # Individual experiences
apps/
  index.html            # Apps listing
  post-title.html       # Individual app details
static/
  images/               # Image assets
data/                   # JSON data source (for editing)
build.py                # Regenerate HTML from JSON
```

## How to Add New Posts

### Option 1: Directly edit HTML (no build needed)
Just create a new `.html` file in the appropriate folder and link it from the listing page.

### Option 2: Edit JSON + run build
Edit the relevant JSON file in `data/`, then run:
```bash
python -X utf8 build.py
```

## Deployment
Push to GitHub `main` branch → automatically deploys to GitHub Pages.
