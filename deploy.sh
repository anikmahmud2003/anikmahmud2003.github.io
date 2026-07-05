#!/bin/bash
# ============================================================
# Deploy script for anik-mahmud-flask to cPanel
# ============================================================
# Instructions:
# 1. Upload the entire project folder to your cPanel host
# 2. SSH into your cPanel or use Terminal from cPanel dashboard
# 3. Run: bash deploy.sh
# ============================================================

echo "=== Setting up Python environment ==="
# cPanel typically uses Python 3.x from /usr/local/bin
python3 -m venv venv
source venv/bin/activate

echo "=== Installing dependencies ==="
pip install --upgrade pip
pip install -r requirements.txt

echo "=== Setting permissions ==="
chmod 755 .
chmod 644 static/images/*
chmod 644 data/*.json

echo ""
echo "=== Deployment Complete ==="
echo ""
echo "Next steps in cPanel:"
echo "1. Go to 'Setup Python App' in cPanel"
echo "2. Python version: 3.12"
echo "3. Application root: /home/username/anik-mahmud-flask"
echo "4. Application startup file: passenger_wsgi.py"
echo "5. Application entry point: application"
echo "6. Environment variables:"
echo "   SITE_URL = https://anik-mahmud.online"
echo "   JWT_SECRET = (generate a random secret)"
echo "7. Save and start the app"
echo ""
echo "Also point your domain's DocumentRoot to:"
echo "  /home/username/anik-mahmud-flask or a public/ subfolder"
echo "  (cPanel Python apps handle routing automatically)"
