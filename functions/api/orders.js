import { json, notifyTelegram } from "../_lib.js";

const SERVICES = new Set([
  "Видео и монтаж", "SMM и оформление", "Логотипы и дизайн",
  "Telegram-боты", "Сайты и приложения"
]);

export async function onRequestPost({ request, env }) {
  if (!env.DB) return json({ error: "База данных ещё не подключена." }, 503);
  let data;
  try { data = await request.json(); } catch { return json({ error: "Некорректный JSON." }, 400); }

  const name = String(data.name || "").trim().slice(0, 80);
  const contact = String(data.contact || "").trim().slice(0, 120);
  const service = String(data.service || "").trim();
  const details = String(data.details || "").trim().slice(0, 2000);
  if (!name || !contact || !SERVICES.has(service)) {
    return json({ error: "Проверьте имя, контакт и выбранную услугу." }, 400);
  }

  const createdAt = new Date().toISOString();
  const result = await env.DB.prepare(
    "INSERT INTO orders (name, contact, service, details, status, created_at, updated_at) VALUES (?, ?, ?, ?, 'new', ?, ?)"
  ).bind(name, contact, service, details, createdAt, createdAt).run();

  const order = { id: result.meta.last_row_id, name, contact, service, details };
  const notified = await notifyTelegram(env, order);
  return json({ ok: true, order_id: order.id, status: "new", notification_sent: notified }, 201);
}
