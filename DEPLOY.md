# Deploy to cPanel (anik-mahmud.online)

## Prerequisites

- cPanel access with **Setup Python App** feature
- Domain `anik-mahmud.online` pointed to your hosting

---

## How It Works

The app uses **SQLite** for storage (no external database needed).

- Database file: `data/database.db` (auto-created on first run)
- Data is migrated from the old JSON files on first deploy

---

## Step 1: Upload Files

**Via Git (recommended):**
```bash
cd /home/anikmahm
git clone https://github.com/anikmahmud2003/anik-mahmud.git anik
cd anik
```

**Or via File Manager:** Upload and extract the zip file to `/home/anikmahm/anik/`

---

## Step 2: Set Up Python App in cPanel

1. Go to **cPanel** → **Setup Python App**
2. Click **Create Application**
3. Fill in:

   | Field | Value |
   |-------|-------|
   | **Python version** | 3.12 |
   | **Application root** | `/home/anikmahm/anik` |
   | **Application URL** | `https://anik-mahmud.online` |
   | **Application startup file** | `passenger_wsgi.py` |
   | **Application entry point** | `application` |
   | **Requirements file** | `requirements.txt` |

4. Add these **Environment Variables**:

   | Variable | Value |
   |----------|-------|
   | `SITE_URL` | `https://anik-mahmud.online` |
   | `JWT_SECRET` | `your-long-random-secret-here` |
   | `FLASK_ENV` | `production` |

5. Click **Create** — cPanel will install dependencies automatically.

---

## Step 3: Migrate Data

After the app is created, in **Setup Python App**, go to your app's **Actions** → **Run command** and run:

```
python3 migrate_to_sqlite.py
```

This imports your existing JSON data into SQLite.

Then **Restart** the app.

---

## Step 4: Set Permissions

In **File Manager**, set:

```
chmod 755 /home/anikmahm/anik
chmod 755 /home/anikmahm/anik/data
chmod 644 /home/anikmahm/anik/data/database.db
```

---

## Step 5: Verify

- Visit `https://anik-mahmud.online` — home page should load
- Visit `https://anik-mahmud.online/admin/login` — login page
- Login with: `anikmahmud2003@gmail.com` / `Anik@mahmud1234`

---

## Troubleshooting

### 500 Internal Server Error
Check the error log in **Setup Python App** → **Actions** → **View Error Log**
Or SSH: `cat /home/anikmahm/anik/logs/error.log`

### Database errors
If `data/database.db` gets corrupted, delete it and re-run:
```
python3 migrate_to_sqlite.py
```

### "App not yet accessible"
Wait 2-3 minutes after creation, then restart from **Setup Python App**.

### Static files not loading
The `passenger_wsgi.py` serves static files automatically from the `static/` folder.
