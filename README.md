# MEDIA PRO 1.0 — backend starter

Russian-language digital studio website/PWA and Flask API for receiving customer requests.

## Included
- `index.html`: customer-facing mobile web app served at `/`.
- `manifest.webmanifest`, `sw.js`, `icon.svg`: Android-friendly install metadata and PWA assets.
- `app.py`: Flask API, PostgreSQL (hosted) or SQLite (local development), Telegram notifications and webhook callback handling.
- `admin.html`: admin dashboard at `/admin`, protected by an API key.
- `tests/test_app.py`: automated API tests.
- `.env.example`: variable names only; never commit real secrets.

## Local development
1. Install Python 3.11+.
2. Run `python -m pip install -r requirements.txt`.
3. Leave `DATABASE_URL` empty to use local SQLite, or set it to a PostgreSQL connection string.
4. Set secrets in environment variables; never commit them.
5. Run `python app.py` and check `http://127.0.0.1:8000/health`.

## Database setup with the existing Neon project (free tier)

The PostgreSQL database is already prepared in Neon:
- Project: `twilight-cloud-42830434`
- Branch: `br-nameless-rain-bhbvc2z3`
- Region: Frankfurt (`aws-eu-central-1`)
- Table: `public.orders` (created and schema-checked)

When creating the Render Blueprint, Render will ask for `DATABASE_URL`. In Neon, open the `production` branch → **Connect** → choose the `neondb` connection string, then paste it directly into Render's secret field. Never paste it into GitHub, screenshots, or chat. The Blueprint generates `ADMIN_API_KEY` automatically; optional Telegram variables are initially blank.

Do not create a second paid database in Render. The existing Neon database is intended for this deployment.

## Render deployment settings

The root `render.yaml` defines a free Python web service in Frankfurt:
- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:app --bind 0.0.0.0:$PORT`
- Health check: `/health`
- Required secret: `DATABASE_URL` (Neon)
- Generated secret: `ADMIN_API_KEY`

After deployment, verify `https://YOUR-SERVICE.onrender.com/health` returns JSON with `"ok": true` and `"database": "ok"`.

## After deployment

1. Open `/` for the customer app and `/admin` for the admin dashboard.
2. Telegram notifications are not active until a bot token and admin chat ID are configured.
3. Submit a test order and confirm it remains after a restart.
4. Keep the admin dashboard key private.

## Android installation
Host the app over HTTPS, open it in a supported Android browser, then choose **Install app** / **Add to Home screen**. This creates an installable PWA shortcut, not a signed APK. APK/AAB packaging and signing are a separate step.

## Production readiness
This repository is a backend starter, not a live production service. Hosting, database credentials, Telegram webhook, backups, rate limiting, abuse protection, audit history, and privacy/retention controls still need configuration and testing. Do not accept real customer data until those steps are complete.
