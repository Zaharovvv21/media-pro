import os, sqlite3, secrets, html
from datetime import datetime, timezone
from flask import Flask, request, jsonify, abort
import requests

app = Flask(__name__)
DB_PATH = os.getenv('DATABASE_PATH', 'media_pro.db')
BOT_TOKEN = os.getenv('BOT_TOKEN', '')
ADMIN_CHAT_ID = os.getenv('ADMIN_CHAT_ID', '')
WEBHOOK_SECRET = os.getenv('WEBHOOK_SECRET', '')
ALLOWED_ORIGIN = os.getenv('ALLOWED_ORIGIN', '*')

STATUSES = {'new': 'Новый', 'in_progress': 'В работе', 'done': 'Завершён', 'cancelled': 'Отменён'}

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, contact TEXT NOT NULL, service TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'new',
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL)''')

@app.after_request
def cors(response):
    origin = request.headers.get('Origin', '')
    if ALLOWED_ORIGIN == '*' or origin == ALLOWED_ORIGIN:
        response.headers['Access-Control-Allow-Origin'] = ALLOWED_ORIGIN if ALLOWED_ORIGIN == '*' else origin
        response.headers['Vary'] = 'Origin'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, X-Telegram-Bot-Api-Secret-Token'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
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
    allowed_services = {'Видео и монтаж', 'SMM и оформление', 'Логотипы и дизайн', 'Telegram-боты', 'Сайты и приложения'}
    if not name or not contact or service not in allowed_services:
        return jsonify(error='Проверьте имя, контакт и выбранную услугу.'), 400
    now = datetime.now(timezone.utc).isoformat()
    with db() as conn:
        cur = conn.execute('INSERT INTO orders(name,contact,service,details,created_at,updated_at) VALUES(?,?,?,?,?,?)', (name, contact, service, details, now, now))
        order_id = cur.lastrowid
    if BOT_TOKEN and ADMIN_CHAT_ID:
        message = (f"<b>Новая заявка MEDIA PRO №{order_id}</b>\n"
                   f"Имя: {html.escape(name)}\nКонтакт: {html.escape(contact)}\n"
                   f"Услуга: {html.escape(service)}\nЗадача: {html.escape(details or 'Не указана')}\n"
                   f"Статус: {STATUSES['new']}")
        try:
            requests.post(f'https://api.telegram.org/bot{BOT_TOKEN}/sendMessage',
                          json={'chat_id': ADMIN_CHAT_ID, 'text': message, 'parse_mode': 'HTML', 'reply_markup': {'inline_keyboard': [[{'text': 'В работе', 'callback_data': f'status:{order_id}:in_progress'}, {'text': 'Завершён', 'callback_data': f'status:{order_id}:done'}], [{'text': 'Отменён', 'callback_data': f'status:{order_id}:cancelled'}]]}}, timeout=12).raise_for_status()
        except requests.RequestException:
            app.logger.exception('Order saved, but Telegram notification failed')
    return jsonify(ok=True, order_id=order_id, status='new'), 201

@app.route('/health', methods=['GET'])
def health():
    return jsonify(ok=True, service='MEDIA PRO API')

@app.route('/telegram/webhook', methods=['POST'])
def telegram_webhook():
    if not WEBHOOK_SECRET or request.headers.get('X-Telegram-Bot-Api-Secret-Token') != WEBHOOK_SECRET:
        abort(403)
    update = request.get_json(silent=True) or {}
    callback = update.get('callback_query') or {}
    data = callback.get('data', '')
    user_id = str((callback.get('from') or {}).get('id', ''))
    if not ADMIN_CHAT_ID or user_id != str(ADMIN_CHAT_ID):
        return jsonify(ok=True)
    if data.startswith('status:'):
        try:
            _, order_id, status = data.split(':', 2)
            order_id = int(order_id)
            if status not in STATUSES:
                raise ValueError()
            now = datetime.now(timezone.utc).isoformat()
            with db() as conn:
                conn.execute('UPDATE orders SET status=?, updated_at=? WHERE id=?', (status, now, order_id))
            requests.post(f'https://api.telegram.org/bot{BOT_TOKEN}/answerCallbackQuery', json={'callback_query_id': callback.get('id'), 'text': f'Статус: {STATUSES[status]}'}, timeout=8)
            msg = callback.get('message') or {}
            chat_id = (msg.get('chat') or {}).get('id')
            message_id = msg.get('message_id')
            if chat_id and message_id:
                requests.post(f'https://api.telegram.org/bot{BOT_TOKEN}/editMessageReplyMarkup', json={'chat_id': chat_id, 'message_id': message_id, 'reply_markup': {'inline_keyboard': []}}, timeout=8)
        except (ValueError, requests.RequestException):
            app.logger.exception('Could not update order status')
    return jsonify(ok=True)

# Admin notification uses status buttons. The webhook endpoint can be enabled after deployment.
@app.route('/api/orders/<int:order_id>', methods=['GET'])
def get_order(order_id):
    # Deliberately disabled until a separately authenticated admin interface is configured.
    return jsonify(error='Admin API is not enabled in this starter build.'), 501

init_db()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', '8000')))
