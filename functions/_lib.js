export const STATUSES = {
  new: "Новая",
  in_progress: "В работе",
  done: "Завершена",
  cancelled: "Отменена"
};

export function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" }
  });
}

export async function requireAdmin(request, env) {
  const supplied = request.headers.get("X-Admin-Key") || "";
  const expected = env.ADMIN_API_KEY || "";
  if (!expected || supplied.length !== expected.length) return false;
  let diff = 0;
  for (let i = 0; i < expected.length; i++) diff |= supplied.charCodeAt(i) ^ expected.charCodeAt(i);
  return diff === 0;
}

export async function notifyTelegram(env, order) {
  if (!env.BOT_TOKEN || !env.ADMIN_CHAT_ID) return false;
  const escape = (s) => String(s || "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  const text = [
    `<b>Новая заявка MEDIA PRO №${order.id}</b>`,
    `Имя: ${escape(order.name)}`,
    `Контакт: ${escape(order.contact)}`,
    `Услуга: ${escape(order.service)}`,
    `Задача: ${escape(order.details || "Не указана")}`,
    "Статус: Новая"
  ].join("\n");
  try {
    const response = await fetch(`https://api.telegram.org/bot${env.BOT_TOKEN}/sendMessage`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: env.ADMIN_CHAT_ID, text, parse_mode: "HTML" })
    });
    return response.ok;
  } catch {
    return false;
  }
}
