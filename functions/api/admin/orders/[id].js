import { json, requireAdmin, STATUSES } from "../../../_lib.js";

export async function onRequestPatch({ request, env, params }) {
  if (!(await requireAdmin(request, env))) return json({ error: "Доступ запрещён." }, 401);
  if (!env.DB) return json({ error: "База данных не подключена." }, 503);
  const id = Number(params.id);
  if (!Number.isSafeInteger(id) || id < 1) return json({ error: "Некорректный номер заявки." }, 400);
  let data;
  try { data = await request.json(); } catch { return json({ error: "Некорректный JSON." }, 400); }
  const status = data.status;
  if (!Object.hasOwn(STATUSES, status)) return json({ error: "Недопустимый статус." }, 400);
  const updatedAt = new Date().toISOString();
  const result = await env.DB.prepare("UPDATE orders SET status = ?, updated_at = ? WHERE id = ?")
    .bind(status, updatedAt, id).run();
  if (!result.meta.changes) return json({ error: "Заявка не найдена." }, 404);
  return json({ ok: true, order_id: id, status });
}
