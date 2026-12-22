# MEDIA PRO 1.0 — backend starter

Russian-language digital studio landing page and Flask API for receiving customer requests.

## Included
- `index.html`: customer-facing mobile web app / installable PWA shell, served by Flask at `/`.
- `manifest.webmanifest`, `sw.js`, `icon.svg`: Android-friendly install metadata, offline app shell and brand icon.
- `app.py`: Flask API, SQLite order storage, Telegram notifications and webhook callback handling; also serves the customer app at `/`, admin dashboard at `/admin`, and PWA assets.
- `admin.html`: admin dashboard protected by an API key.
- `tests/test_app.py`: basic automated API tests.
- `.env.example`: required environment variable names only; never commit real secrets.
- `Procfile`: Gunicorn start command.

## Local setup
1. Install Python 3.11+.
2. Run `python -m pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set strong unique secrets.
4. Run `python app.py`.
5. Check `http://127.0.0.1:8000/health`.

## Deployment configuration
Set these variables in the hosting provider's secret/environment settings:
- `BOT_TOKEN`: Telegram bot token.
- `ADMIN_CHAT_ID`: numeric Telegram administrator chat/user ID. The administrator must first open the bot and press Start.
- `ADMIN_API_KEY`: long random secret for the admin dashboard.
- `WEBHOOK_SECRET`: long random secret for Telegram webhook verification.
- `ALLOWED_ORIGIN`: exact HTTPS origin hosting the customer page; do not use `*` in production.
- `DATABASE_PATH`: path on persistent mounted storage, e.g. `/var/data/media_pro.db`. On Render, this must be the path inside a persistent disk mount; the app now refuses to start on Render if this variable is missing.

After deployment:
1. Set Telegram webhook to `https://YOUR_API_HOST/telegram/webhook`, with Telegram's `secret_token` equal to `WEBHOOK_SECRET`.
2. The customer website and API share the same Render HTTPS origin; `API_BASE` is detected automatically. Open `/` for the customer app and `/admin` for the admin dashboard.
3. Host `index.html` and `admin.html` over HTTPS. Keep the admin page private and do not share its API key.
4. Verify `/health`, submit a test order, confirm the Telegram message, update its status, and verify database persistence after a service restart.

## Optional: publish the customer website separately with GitHub Pages
1. Open repository Settings → Pages.
2. Under Build and deployment, choose GitHub Actions as the source.
3. Open Actions → Publish MEDIA PRO website → Run workflow, select the `feature/backend-setup` branch, and start it.
4. After the workflow succeeds, use the published HTTPS address shown in the deployment summary.
5. The public website bundle is isolated in `site/`; the admin dashboard and backend source are not included.

The first automated attempt confirmed that Pages is not enabled for this repository yet. A repository owner must choose GitHub Actions in Settings → Pages before the manual deployment can run.

## Install on Android (PWA)
1. Host the customer web files (`index.html`, `manifest.webmanifest`, `sw.js`, `icon.svg`) at the site root over HTTPS.
2. Open the site in Chrome on Android.
3. Use the browser menu → Install app / Add to Home screen (the exact label depends on the browser).
4. This creates an installable web app shortcut, not a signed APK. A signed Android APK/AAB still requires a separate Android packaging and signing step after the public HTTPS site is ready.

## Important limitations
This is a backend starter, not a live production service. Hosting has not been configured, no secrets have been entered, no Telegram webhook has been registered, and no live end-to-end deployment test has been performed. SQLite must be placed on persistent storage. Before a public commercial launch, add rate limiting, abuse protection, backups, audit history, privacy/retention controls, and preferably managed PostgreSQL for multi-client scale.
