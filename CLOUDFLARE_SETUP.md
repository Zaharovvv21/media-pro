# MEDIA PRO — Cloudflare Pages setup

This branch contains a Cloudflare Pages version of the demo app.

## Pages project

1. In Cloudflare, open **Workers & Pages** and create a **Pages** project from Git.
2. Connect GitHub and select `Zaharovvv21/media-pro`.
3. Select branch `cloudflare-pages`.
4. Leave the build command empty.
5. Set the build output directory to `public`.
6. Deploy.

The customer app and admin page are served from the same Pages domain:
- `/` — customer app
- `/admin.html` — admin dashboard

## D1 database

Create a D1 database named `media-pro-db`. In its SQL console, run the contents of `schema.sql`.

Add a D1 binding to the Pages project:
- Binding name: `DB`
- Database: `media-pro-db`

The binding name must be exactly `DB`.

## Environment variables

Add these as encrypted secrets/environment variables in the Pages project settings:

- `ADMIN_API_KEY` — a long, unique admin password.
- `BOT_TOKEN` — optional Telegram bot token.
- `ADMIN_CHAT_ID` — optional numeric Telegram chat ID.

Never put real values in GitHub files, commits, screenshots, or public messages. Do not send secrets to anyone in chat.

## Important

- The Telegram notification is optional; database storage works without Telegram credentials.
- The admin dashboard uses the same Pages domain. Open `/admin.html` and enter only the admin key.
- This is a demo deployment, not a finished commercial service. Test with fictional data first.
- Before collecting real customer contact details, arrange appropriate adult oversight, a clear privacy notice, secure retention/deletion rules, and any required legal review. Do not collect payment details in this app.
- The old Flask files remain in the repository as a reference; Cloudflare Pages uses the Functions in `functions/` and static files in `public/`.
