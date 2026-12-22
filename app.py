import os, sqlite3, html, hmac
from datetime import datetime, timezone
from flask import Flask, request, jsonify, abort, send_from_directory
import requests
import psycopg
from psycopg.rows import dict_row

app = Flask(__name__)
DATABASE_URL = os.getenv('DATABASE_URL', '').strip()
DB_PATH = os.getenv('DATABASE_PATH', 'media_pro.db').strip() or 'media_pro.db'
# Render's local filesystem is ephemeral. Use a managed PostgreSQL URL or
# explicitly mounted persistent storage; never silently store production orders
# in the disposable container filesystem.
if os.getenv('RENDER') and not DATABASE_URL and not os.getenv('DATABASE_PATH', '').strip():
    raise RuntimeError('Set DATABASE_URL to a managed PostgreSQL database or DATABASE_PATH to a mounted persistent disk.')
BOT_TOKEN = os.getenv('BOT_TOKEN', '')
ADMIN_CHAT_ID = os.getenv('ADMIN_CHAT_ID', '')
ADMIN_API_KEY = os.getenv('ADMIN_API_KEY', '')
WEBHOOK_SECRET = os.getenv('WEBHOOK_SECRET', '')
ALLOWED_ORIGIN = os.getenv('ALLOWED_ORIGIN', '')
STATUSES = {'new': 'Новый', 'in_progress': 'В работе', 'done': 'Завершён', 'cancelled': 'Отменён'}
SERVICES = {'Видео и монтаж', 'SMM и оформление', 'Логотипы и дизайн', 'Telegram-боты', 'Сайты и приложения'}

def db():
    if DATABASE_URL:
        return psycopg.connect(DATABASE_URL, row_factory=dict_row)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def execute(conn, query, params=()):
    if DATABASE_URL:
        query = query.replace('?', '%s')
    return conn.execute(query, params)

def init_db():
    if DATABASE_URL:
        create_table = '''CREATE TABLE IF NOT EXISTS orders (
            id BIGSERIAL PRIMARY KEY, name TEXT NOT NULL, contact TEXT NOT NULL,
            service TEXT NOT NULL, details TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'new',
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL)'''
    else:
        create_table = '''CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, contact TEXT NOT NULL,
            service TEXT NOT NULL, details TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'new',
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL)'''
    with db() as conn:
        execute(conn, create_table)

def require_admin():
    supplied = request.headers.get('X-Admin-Key', '')
    if not ADMIN_API_KEY or not supplied or not hmac.compare_digest(supplied, ADMIN_API_KEY):
        abort(401)

@app.after_request
def cors(response):
    origin = request.headers.get('Origin', '')
    if origin and ALLOWED_ORIGIN and origin == ALLOWED_ORIGIN:
        response.headers['Access-Control-Allow-Origin'] = origin
        response.headers['Vary'] = 'Origin'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, X-Admin-Key, X-Telegram-Bot-Api-Secret-Token'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PATCH, OPTIONS'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    return response

@app.route('/api/orders', methods=['POST', 'OPTIONS'])
def create_order():
    if request.method == 'OPTIONS':
        return ('', 204)
    data = request.get_json(silent=True) or {}
    name = str(data.get('name', '')).strip()[:80]
    contact = str(data.get('contact', '')).strip()[:120]
    service = str(data.get('service', '')).strip()[:100]
    details = str(data.get('details', '')).strip()[:2000]
    if not name or not contact or service not in SERVICES:
        return jsonify(error='Проверьте имя, контакт и выбранную услугу.'), 400
    now = datetime.now(timezone.utc).isoformat()
    with db() as conn:
        cur = execute(conn, 'INSERT INTO orders(name,contact,service,details,created_at,updated_at) VALUES(?,?,?,?,?,?) RETURNING id',
                       (name, contact, service, details, now, now))
        order_id = cur.fetchone()['id']
    if BOT_TOKEN and ADMIN_CHAT_ID:
        message = (f"<b>Новая заявка MEDIA PRO №{order_id}</b>\n"
                   f"Имя: {html.escape(name)}\nКонтакт: {html.escape(contact)}\n"
                   f"Услуга: {html.escape(service)}\nЗадача: {html.escape(details or 'Не указана')}\n"
                   f"Статус: {STATUSES['new']}")
        try:
            resp = requests.post(f'https://api.telegram.org/bot{BOT_TOKEN}/sendMessage',
                json={'chat_id': ADMIN_CHAT_ID, 'text': message, 'parse_mode': 'HTML',
                      'reply_markup': {'inline_keyboard': [[
                          {'text': 'В работе', 'callback_data': f'status:{order_id}:in_progress'},
                          {'text': 'Завершён', 'callback_data': f'status:{order_id}:done'}],
                          [{'text': 'Отменён', 'callback_data': f'status:{order_id}:cancelled'}]]}}, timeout=12)
            resp.raise_for_status()
        except requests.RequestException:
            app.logger.exception('Order saved, but Telegram notification failed')
    return jsonify(ok=True, order_id=order_id, status='new'), 201


ROOT_DIR = os.path.dirname(os.path.abspath(__file__))

@app.route('/', methods=['GET'])
def customer_site():
    return send_from_directory(ROOT_DIR, 'index.html')

@app.route('/admin', methods=['GET'])
def admin_site():
    return send_from_directory(ROOT_DIR, 'admin.html')

@app.route('/manifest.webmanifest', methods=['GET'])
def pwa_manifest():
    return send_from_directory(ROOT_DIR, 'manifest.webmanifest')

@app.route('/sw.js', methods=['GET'])
def service_worker():
    response = send_from_directory(ROOT_DIR, 'sw.js')
    response.headers['Service-Worker-Allowed'] = '/'
    response.headers['Cache-Control'] = 'no-cache'
    return response

@app.route('/icon.svg', methods=['GET'])
def app_icon():
    return send_from_directory(ROOT_DIR, 'icon.svg')

@app.route('/health', methods=['GET'])
def health():
    try:
        with db() as conn:
            execute(conn, 'SELECT 1').fetchone()
    except (sqlite3.Error, psycopg.Error):
        app.logger.exception('Database health check failed')
        return jsonify(ok=False, service='MEDIA PRO API', database='unavailable'), 503
    return jsonify(ok=True, service='MEDIA PRO API', database='ok')

@app.route('/api/admin/orders', methods=['GET', 'OPTIONS'])
def list_orders():
    if request.method == 'OPTIONS':
        return ('', 204)
    require_admin()
    with db() as conn:
        rows = execute(conn, 'SELECT * FROM orders ORDER BY id DESC LIMIT 200').fetchall()
    return jsonify(orders=[dict(row) for row in rows])

@app.route('/api/admin/orders/<int:order_id>', methods=['PATCH', 'OPTIONS'])
def update_order(order_id):
    if request.method == 'OPTIONS':
        return ('', 204)
    require_admin()
    data = request.get_json(silent=True) or {}
    status = data.get('status')
    if status not in STATUSES:
        return jsonify(error='Недопустимый статус.'), 400
    now = datetime.now(timezone.utc).isoformat()
    with db() as conn:
        cur = execute(conn, 'UPDATE orders SET status=?, updated_at=? WHERE id=?', (status, now, order_id))
        if cur.rowcount == 0:
            return jsonify(error='Заявка не найдена.'), 404
    return jsonify(ok=True, order_id=order_id, status=status)

@app.route('/telegram/webhook', methods=['POST'])
def telegram_webhook():
    supplied_secret = request.headers.get('X-Telegram-Bot-Api-Secret-Token', '')
    if not WEBHOOK_SECRET or not supplied_secret or not hmac.compare_digest(supplied_secret, WEBHOOK_SECRET):
        abort(403)
    update = request.get_json(silent=True) or {}
    callback = update.get('callback_query') or {}
    data = callback.get('data', '')
    user_id = str((callback.get('from') or {}).get('id', ''))
    message_chat_id = str(((callback.get('message') or {}).get('chat') or {}).get('id', ''))
    if (not ADMIN_CHAT_ID or user_id != str(ADMIN_CHAT_ID)
            or message_chat_id != str(ADMIN_CHAT_ID)):
        return jsonify(ok=True)
    if data.startswith('status:'):
        try:
            _, order_id, status = data.split(':', 2)
            order_id = int(order_id)
            if status not in STATUSES:
                raise ValueError()
            now = datetime.now(timezone.utc).isoformat()
            with db() as conn:
                cur = execute(conn, 'UPDATE orders SET status=?, updated_at=? WHERE id=?', (status, now, order_id))
                if cur.rowcount == 0:
                    requests.post(f'https://api.telegram.org/bot{BOT_TOKEN}/answerCallbackQuery',
                        json={'callback_query_id': callback.get('id'), 'text': 'Заявка не найдена.'}, timeout=8).raise_for_status()
                    return jsonify(ok=True, order_found=False)
            requests.post(f'https://api.telegram.org/bot{BOT_TOKEN}/answerCallbackQuery',
                json={'callback_query_id': callback.get('id'), 'text': f'Статус: {STATUSES[status]}'}, timeout=8).raise_for_status()
            msg = callback.get('message') or {}
            chat_id = (msg.get('chat') or {}).get('id')
            message_id = msg.get('message_id')
            if chat_id and message_id:
                requests.post(f'https://api.telegram.org/bot{BOT_TOKEN}/editMessageReplyMarkup',
                    json={'chat_id': chat_id, 'message_id': message_id, 'reply_markup': {'inline_keyboard': []}}, timeout=8)
        except (ValueError, requests.RequestException):
            app.logger.exception('Could not update order status')
    return jsonify(ok=True)

init_db()
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '8000')))
