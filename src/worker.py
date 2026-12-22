from pyodide.ffi import run_sync
from flask import Response, request
from workers import wsgi

import psycopg
from psycopg.rows import dict_row
import app as service

# Cloudflare exposes Hyperdrive and static assets through the WSGI request environment.
# The binding ID is configured in wrangler.jsonc; credentials stay inside Cloudflare.
def cloudflare_db():
    env = request.environ["workers.env"]
    hd = env.HYPERDRIVE
    return psycopg.connect(
        host=hd.host,
        port=int(hd.port),
        user=hd.user,
        password=hd.password,
        dbname=hd.database,
        sslmode="disable",
        row_factory=dict_row,
    )

def cloudflare_asset(directory, filename):
    env = request.environ["workers.env"]
    asset_response = run_sync(env.ASSETS.fetch(f"https://assets.local/{filename}"))
    body = run_sync(asset_response.bytes())
    return Response(body, status=asset_response.status, headers=asset_response.headers)

# Tell the existing Flask SQL helper to use PostgreSQL parameter placeholders.
service.DATABASE_URL = "cloudflare-hyperdrive"
service.db = cloudflare_db
service.send_from_directory = cloudflare_asset

# The Neon orders table already exists; do not run schema creation at import time.
app = service.app
Default = wsgi.entrypoint(app)
