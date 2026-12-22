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

## Render database setup (required before accepting real orders)
1. In Render Dashboard choose **New + → PostgreSQL**.
2. Create a database in the same region as the web service. For testing, choose a plan currently available to the account; check the price/expiry shown by Render before creating it.
3. After creation, open the database's **Connect** page and copy its **Internal Database URL**. Keep it private.
4. Open the `media-pro-backend` web service → **Environment** and add `DATABASE_URL` with that Internal Database URL as its value.
5. Save changes and redeploy. The app creates its `orders` table automatically at startup.
6. Verify `https://YOUR-SERVICE.onrender.com/health` returns JSON with `"ok": true` and `"database": "ok"`.

The app intentionally refuses to start on Render if neither `DATABASE_URL` nor a mounted persistent `DATABASE_PATH` is configured. Do not use SQLite on an ephemeral free web-service filesystem for customer orders.

## Render web service settings
- Runtime: Python
- Branch: `main`
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app --bind 0.0.0.0:$PORT`
- Health check path: `/health`

Environment variables to configure in Render:
- `DATABASE_URL`: Internal Database URL from the Render PostgreSQL database.
- `BOT_TOKEN`: Telegram bot token (secret).
- `ADMIN_CHAT_ID`: numeric admin Telegram chat/user ID.
- `ADMIN_API_KEY`: long random secret for the admin dashboard.
- `WEBHOOK_SECRET`: long random secret for Telegram webhook verification.
- `ALLOWED_ORIGIN`: exact HTTPS origin of the customer app. If app and API share the same Render service, this can be the service origin.

## After deployment
1. Open `/` for the customer app and `/admin` for the admin dashboard.
2. Set Telegram webhook to `https://YOUR-SERVICE.onrender.com/telegram/webhook`, with Telegram's `secret_token` equal to `WEBHOOK_SECRET`.
3. Submit a test order, verify the Telegram notification, update its status, and confirm the order remains after a redeploy/restart.
4. Keep the admin dashboard key private.

## Android installation
Host the app over HTTPS, open it in a supported Android browser, then choose **Install app** / **Add to Home screen**. This creates an installable PWA shortcut, not a signed APK. APK/AAB packaging and signing are a separate step.

## Production readiness
This repository is a backend starter, not a live production service. Hosting, database credentials, Telegram webhook, backups, rate limiting, abuse protection, audit history, and privacy/retention controls still need configuration and testing. Do not accept real customer data until those steps are complete.
