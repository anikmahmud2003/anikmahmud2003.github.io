# Deploy to cPanel (anik-mahmud.online)

## Prerequisites

- cPanel access with **Setup Python App** feature
- Domain `anik-mahmud.online` pointed to your hosting
- SSH access or cPanel Terminal

---

## Step 1: Upload Files

Upload the entire `anik-mahmud-flask` folder to your cPanel host.  
You can use:

- **cPanel File Manager** → Upload → Extract
- **FTP/SFTP** (FileZilla, etc.)
- **Git** → SSH in and `git clone` (the repo is at `https://github.com/anikmahmud2003/anik-mahmud`)

---

## Step 2: Set Up Python App in cPanel

1. Go to **cPanel** → **Setup Python App**
2. Click **Create Application**
3. Fill in:

   | Field | Value |
   |-------|-------|
   | **Python version** | 3.12 (or 3.11 / 3.10) |
   | **Application root** | `/home/username/anik-mahmud-flask` |
   | **Application URL** | `https://anik-mahmud.online` |
   | **Application startup file** | `passenger_wsgi.py` |
   | **Application entry point** | `application` |
   | **Environment variables** | See below |

4. Add these **Environment Variables**:

   | Variable | Value |
   |----------|-------|
   | `SITE_URL` | `https://anik-mahmud.online` |
   | `JWT_SECRET` | `your-long-random-secret-here` |
   | `FLASK_ENV` | `production` |

5. Click **Create** — cPanel will run `pip install -r requirements.txt` automatically.

---

## Step 3: Verify

1. Visit `https://anik-mahmud.online` — home page should load
2. Visit `https://anik-mahmud.online/admin/login` — login page
3. Login with: `anikmahmud2003@gmail.com` / `Anik@mahmud1234`

---

## Troubleshooting

### 500 Internal Server Error
Check the Python app error log:
```
/home/username/anik-mahmud-flask/logs/error.log
```
Or from cPanel: **Setup Python App** → **View Error Log**

### Static files not loading (images)
The `passenger_wsgi.py` will serve static files from `static/` folder automatically.  
If issues persist, add this to a `.htaccess` in the app root:

```
RewriteEngine On
RewriteCond %{REQUEST_URI} ^/static/
RewriteRule ^static/(.*)$ /static/$1 [L]
```

### "App not yet accessible" message
Wait 2-3 minutes after creation, or restart the app from **Setup Python App** → **Restart**

### Permission denied
```bash
chmod -R 755 /home/username/anik-mahmud-flask
chmod 644 /home/username/anik-mahmud-flask/data/*.json
```

---

## Manual Setup (via SSH)

If you prefer SSH:

```bash
cd /home/username
git clone https://github.com/anikmahmud2003/anik-mahmud.git
cd anik-mahmud

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Set env vars in cPanel UI (Step 2 above)
# Then restart from cPanel
```
