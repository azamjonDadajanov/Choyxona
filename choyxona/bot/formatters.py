"""Text rendering helpers shared by bot handlers and tests."""
from __future__ import annotations

ORDER_STATUS_LABELS = {
    "NEW": "Yangi",
    "ACCEPTED": "Qabul qilindi",
    "PREPARING": "Tayyorlanmoqda",
    "READY": "Tayyor",
    "SERVED": "Berildi",
    "COMPLETED": "Yakunlandi",
    "CANCELLED": "Bekor qilindi",
    "REJECTED": "Rad etildi",
}

RESERVATION_STATUS_LABELS = {
    "PENDING": "Kutilmoqda",
    "CONFIRMED": "Tasdiqlangan",
    "REJECTED": "Rad etilgan",
    "CANCELLED": "Bekor qilingan",
    "COMPLETED": "Yakunlangan",
    "NO_SHOW": "Kelmadi",
}

ORDER_TYPE_LABELS = {"DINE_IN": "Zaldа", "TAKEAWAY": "Olib ketish", "PREORDER": "Oldindan buyurtma"}

ORDER_ACTION_LABELS = {
    "accept": "✅ Qabul qilish",
    "reject": "❌ Rad etish",
    "prepare": "👨‍🍳 Tayyorlashni boshlash",
    "ready": "🍽 Tayyor",
    "serve": "🤝 Berildi",
    "complete": "🏁 Yakunlash",
    "cancel": "🚫 Bekor qilish",
}

RESERVATION_ACTIONS_BY_STATUS = {
    "PENDING": ["confirm", "reject"],
    "CONFIRMED": ["complete", "no_show", "cancel"],
}

RESERVATION_ACTION_LABELS = {
    "confirm": "✅ Tasdiqlash",
    "reject": "❌ Rad etish",
    "cancel": "🚫 Bekor qilish",
    "complete": "🏁 Yakunlash",
    "no_show": "⚠️ Kelmadi",
}

MENU_TEXT = (
    "🍽 <b>Menyu</b>\n"
    "Kategoriyani tanlang:"
)

HELP_TEXT = (
    "🍵 <b>Choyxona boti</b>\n\n"
    "Buyurtma va bron uchun buyruqlar:\n"
    "/menu — menyuni ko‘rish\n"
    "/cart — savatni ko‘rish\n"
    "/order — savatdan olib ketish buyurtmasi\n"
    "/order &lt;id&gt; — buyurtma tafsilotlari\n"
    "/orders — oxirgi buyurtmalarim\n"
    "/cancel &lt;id&gt; — buyurtmani bekor qilish\n"
    "/reserve &lt;YYYY-MM-DD&gt; &lt;HH:MM&gt; &lt;HH:MM&gt; &lt;mehmonlar&gt; — stol bron qilish\n"
    "/reservations — bronlarim\n"
    "/review — oxirgi buyurtmani baholash\n"
    "/profile — profilim\n"
    "/contact — aloqa ma’lumotlari\n"
    "/link &lt;code&gt; — Telegram akkauntni bog‘lash\n\n"
    "Adminlar uchun:\n"
    "/admin — boshqaruv paneli\n"
    "/orders_new — faol buyurtmalar\n"
    "/reservations_new — faol bronlar\n"
    "/summary — bugungi hisobot\n"
    "/lowstock — kam qolgan ombor"
)


def money(value, currency: str = "UZS") -> str:
    try:
        number = float(str(value).replace(",", ""))
    except (TypeError, ValueError):
        number = 0.0
    formatted = f"{number:,.0f}".replace(",", " ")
    return f"{formatted} {currency}"


def order_status(status: str) -> str:
    return ORDER_STATUS_LABELS.get(status, status)


def reservation_status(status: str) -> str:
    return RESERVATION_STATUS_LABELS.get(status, status)


def format_menu(categories: list[dict], currency: str) -> str:
    if not categories:
        return "Menyu hozircha bo‘sh."
    lines = ["🍽 <b>Menyu</b>", ""]
    for category in categories:
        lines.append(f"<b>{category.get('name_ru') or category.get('name')}</b>")
        for item in category.get("items", []):
            lines.append(
                f"• {item['name']} — {money(item['price'], currency)} ({item.get('prep_time_minutes', 0)} daq.)"
            )
        lines.append("")
    return "\n".join(lines).strip()


def format_cart(items: list[dict], total, currency: str) -> str:
    if not items:
        return "🛒 Savatingiz bo‘sh. /menu orqali taom tanlang."
    lines = ["🛒 <b>Savat</b>", ""]
    for entry in items:
        line_total = float(entry["price"]) * entry["quantity"]
        lines.append(f"• {entry['name']} × {entry['quantity']} = {money(line_total, currency)}")
    lines.append("")
    lines.append(f"Jami: <b>{money(total, currency)}</b>")
    return "\n".join(lines)


def format_order_short(order: dict, currency: str) -> str:
    items = ", ".join(order.get("items", [])[:3])
    return (
        f"🧾 #{order['id']} · {order_status(order['status'])} · {money(order['total_amount'], currency)}\n"
        f"{ORDER_TYPE_LABELS.get(order.get('order_type'), order.get('order_type', ''))} · {items or '—'}"
    )


def format_order_detail(order: dict, currency: str) -> str:
    lines = [
        f"🧾 <b>Buyurtma #{order['id']}</b>",
        f"Holat: {order_status(order['status'])}",
        f"Tur: {order.get('order_type_display') or ORDER_TYPE_LABELS.get(order.get('order_type', ''), '')}",
        "",
    ]
    for item in order.get("items", []):
        lines.append(f"• {item['quantity']} × {item['name']} = {money(item['line_total'], currency)}")
    lines += [
        "",
        f"Jami: <b>{money(order['total_amount'], currency)}</b>",
        f"To‘langan: {money(order.get('paid_amount', 0), currency)}",
        f"Qolgan: {money(order.get('remaining_amount', 0), currency)}",
    ]
    if order.get("status_reason"):
        lines.append(f"Sabab: {order['status_reason']}")
    return "\n".join(lines)


def format_reservation_short(reservation: dict) -> str:
    return (
        f"📅 #{reservation['id']} · {reservation['date']} {reservation['start_time']}–{reservation['end_time']} · "
        f"Stol №{reservation['table']} · {reservation['guests']} kishi · {reservation_status(reservation['status'])}"
    )


def format_admin_order(order: dict, currency: str) -> str:
    lines = [
        f"🧾 <b>Buyurtma #{order['id']}</b> — {order_status(order['status'])}",
        f"Mijoz: {order.get('customer_name') or '—'} · {order.get('customer_phone') or '—'}",
    ]
    if order.get("table"):
        lines.append(f"Stol: №{order['table']}")
    lines.append(f"Tur: {order.get('order_type_display') or ORDER_TYPE_LABELS.get(order.get('order_type', ''), '')}")
    lines.append("")
    for item in order.get("items", []):
        lines.append(f"• {item}")
    lines.append("")
    lines.append(f"Jami: <b>{money(order['total_amount'], currency)}</b>")
    return "\n".join(lines)


def format_admin_reservation(reservation: dict) -> str:
    lines = [
        f"📅 <b>Bron #{reservation['id']}</b> — {reservation_status(reservation['status'])}",
        f"Mijoz: {reservation.get('customer_name') or '—'} · {reservation.get('customer_phone') or '—'}",
        f"Sana: {reservation['date']} {reservation['start_time']}–{reservation['end_time']}",
        f"Stol: №{reservation['table']} · {reservation['guests']} kishi",
    ]
    return "\n".join(lines)


def format_summary(summary: dict) -> str:
    currency = summary.get("currency", "UZS")
    lines = [
        f"📊 <b>Bugungi hisobot ({summary.get('date')})</b>",
        f"Daromad (sof): {money(summary.get('revenue_net', 0), currency)}",
        f"Buyurtmalar: {summary.get('orders_total', 0)} (yakunlangan: {summary.get('orders_completed', 0)}, faol: {summary.get('orders_active', 0)})",
        f"Bronlar bugun: {summary.get('reservations_today', 0)} · kutilmoqda: {summary.get('pending_reservations', 0)}",
        f"Kam qolgan mahsulotlar: {summary.get('low_stock_count', 0)}",
    ]
    top_items = summary.get("top_items") or []
    if top_items:
        lines.append("")
        lines.append("Top taomlar:")
        for row in top_items:
            lines.append(f"• {row['name']} — {row['quantity']} ta")
    return "\n".join(lines)


def format_low_stock(items: list[dict]) -> str:
    if not items:
        return "📦 Barcha mahsulotlar yetarli."
    lines = ["📦 <b>Kam qolgan mahsulotlar</b>", ""]
    for item in items:
        lines.append(
            f"• {item['name']}: {float(item['available']):g} {item['unit']} (min: {float(item['min_stock']):g})"
        )
    return "\n".join(lines)
