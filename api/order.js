// Receives an order from the site and sends it to the admin in Telegram.
// Works as a Vercel function and with the local server.js.

const DEFAULT_ADMIN_ID = '8314497926'

const escapeHtml = (value) =>
  String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')

const formatMoney = (n) => `${Number(n).toLocaleString('ru-RU')} so'm`

function validate(body) {
  if (!body || typeof body !== 'object') return 'Noto‘g‘ri so‘rov.'
  const name = typeof body.name === 'string' ? body.name.trim() : ''
  const phone = typeof body.phone === 'string' ? body.phone.trim() : ''
  const note = typeof body.note === 'string' ? body.note.trim() : ''
  const items = Array.isArray(body.items) ? body.items : []

  if (name.length < 2 || name.length > 80) return 'Ism noto‘g‘ri.'
  if (!/^[+\d][\d\s()-]{6,}$/.test(phone) || phone.length > 30) return 'Telefon noto‘g‘ri.'
  if (note.length > 500) return 'Izoh juda uzun.'
  if (items.length === 0 || items.length > 50) return 'Savat bo‘sh.'

  const clean = []
  for (const item of items) {
    const itemName = typeof item?.name === 'string' ? item.name.trim().slice(0, 80) : ''
    const qty = Number(item?.qty)
    const price = Number(item?.price)
    if (!itemName || !Number.isInteger(qty) || qty < 1 || qty > 99) return 'Taom noto‘g‘ri.'
    if (!Number.isInteger(price) || price < 0 || price > 10_000_000) return 'Narx noto‘g‘ri.'
    clean.push({ name: itemName, qty, price })
  }
  return { name, phone, note, items: clean }
}

function buildMessage(order) {
  const total = order.items.reduce((sum, i) => sum + i.qty * i.price, 0)
  const lines = order.items.map((i) => `• ${escapeHtml(i.name)} × ${i.qty} — ${formatMoney(i.price * i.qty)}`)
  return [
    '<b>Yangi buyurtma — Choyxona</b>',
    '',
    ...lines,
    '',
    `<b>Jami:</b> ${formatMoney(total)}`,
    `<b>Ism:</b> ${escapeHtml(order.name)}`,
    `<b>Telefon:</b> ${escapeHtml(order.phone)}`,
    order.note ? `<b>Izoh:</b> ${escapeHtml(order.note)}` : null,
    `<b>Vaqt:</b> ${new Date().toLocaleString('uz-UZ', { timeZone: 'Asia/Tashkent' })}`,
  ]
    .filter((line) => line !== null)
    .join('\n')
}

function sendJson(res, status, payload) {
  res.statusCode = status
  res.setHeader('Content-Type', 'application/json; charset=utf-8')
  res.end(JSON.stringify(payload))
}

export default async function handler(req, res) {
  if (req.method !== 'POST') {
    res.setHeader('Allow', 'POST')
    return sendJson(res, 405, { error: 'Method not allowed' })
  }

  let body = req.body
  if (typeof body === 'string') {
    try {
      body = JSON.parse(body)
    } catch {
      return sendJson(res, 400, { error: 'JSON noto‘g‘ri.' })
    }
  }

  const order = validate(body)
  if (typeof order === 'string') return sendJson(res, 400, { error: order })

  const token = process.env.TELEGRAM_BOT_TOKEN
  const chatId = process.env.TELEGRAM_ADMIN_ID || DEFAULT_ADMIN_ID
  if (!token) {
    console.error('TELEGRAM_BOT_TOKEN is not set')
    return sendJson(res, 500, { error: 'Bot sozlanmagan. Admin bilan bog‘laning.' })
  }

  try {
    const tg = await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        chat_id: chatId,
        text: buildMessage(order),
        parse_mode: 'HTML',
      }),
    })
    const tgData = await tg.json().catch(() => ({}))
    if (!tg.ok || !tgData.ok) {
      console.error('Telegram error', tg.status, tgData.description)
      return sendJson(res, 502, { error: 'Telegramga yuborilmadi. Qayta urinib ko‘ring.' })
    }
  } catch (err) {
    console.error('Telegram request failed', err)
    return sendJson(res, 502, { error: 'Telegramga ulanmadi. Qayta urinib ko‘ring.' })
  }

  return sendJson(res, 200, { ok: true })
}
