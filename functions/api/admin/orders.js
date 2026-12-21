import { json, requireAdmin } from "../../_lib.js";

export async function onRequestGet({ request, env }) {
  if (!(await requireAdmin(request, env))) return json({ error: "Доступ запрещён." }, 401);
  if (!env.DB) return json({ error: "База данных не подключена." }, 503);
  const { results = [] } = await env.DB.prepare(
    "SELECT id, name, contact, service, details, status, created_at, updated_at FROM orders ORDER BY id DESC LIMIT 200"
  ).all();
  return json({ orders: results });
}
