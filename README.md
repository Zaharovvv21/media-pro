# MEDIA PRO — Cloudflare deployment

Russian-language digital studio website/PWA and Flask API for receiving customer requests.

## Project contents
- `index.html`: customer-facing mobile web app.
- `admin.html`: admin dashboard at `/admin`.
- `app.py`: Flask API, order management, PostgreSQL and optional Telegram notifications.
- `public/`: static assets served by Cloudflare Workers.
- `src/worker.py`: Cloudflare Python Worker entry point.
- `wrangler.jsonc`: Cloudflare Worker and static asset configuration.
- `pyproject.toml`: Python Worker dependencies.
- `tests/test_app.py`: local API tests.

## Hosting
The primary deployment target is **Cloudflare Workers Free**. The project is prepared to use the existing Neon PostgreSQL database through Cloudflare Hyperdrive. Render is no longer the deployment path.

Cloudflare's free Workers plan currently includes 100,000 requests per day. Free-tier limits apply; the service may need optimization or a paid plan if usage grows.

## Existing Neon database
The database is already prepared:
- Neon project: `twilight-cloud-42830434`
- Branch: `br-nameless-rain-bhbvc2z3`
- Region: Frankfurt
- Table: `public.orders`

Do not create a second database. Connect the existing Neon database to Cloudflare Hyperdrive. Never put a database password or connection string in GitHub or chat.

## Deployment setup (one-time)
1. Create/sign in to a Cloudflare account and open Workers & Pages.
2. Create a Hyperdrive configuration connected to the existing Neon PostgreSQL database. Use the Neon connection details privately in the Cloudflare dashboard.
3. Copy the Hyperdrive configuration ID. The `hyperdrive[0].id` value in `wrangler.jsonc` is a deliberate placeholder until that ID is supplied.
4. Connect the GitHub repository `Zaharovvv21/media-pro` to Cloudflare Workers Builds and deploy from the `main` branch.
5. Add the Hyperdrive ID to `wrangler.jsonc` and redeploy.
6. Add Worker secrets only through the Cloudflare dashboard:
   - `ADMIN_API_KEY`: a long random admin key.
   - Optional later: `BOT_TOKEN`, `ADMIN_CHAT_ID`, `WEBHOOK_SECRET`.
7. Verify `/health`, `/`, and `/admin`.

The Worker uses the existing Neon table; it does not create, drop, or reset production data.

## Important limits and safety
- Do not enter payment details or upgrade plans just to deploy this MVP.
- Keep database credentials, admin keys, bot tokens, and webhook secrets out of source control and chat.
- Do not collect real customer information until deployment, admin access, backups, rate limiting, and privacy/retention controls have been checked.
- Telegram notifications remain disabled until their secrets are deliberately configured.
- The PWA is installable from an HTTPS browser; this is not yet a signed Android APK/AAB.

## Local development
Install the packages from `requirements.txt`, then run `python app.py`. Local startup initializes SQLite. Hosted Neon schema is already provisioned separately.
