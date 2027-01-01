"""Inline and reply keyboard builders for the bot."""
from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from .formatters import (
    ORDER_ACTION_LABELS,
    RESERVATION_ACTION_LABELS,
    RESERVATION_ACTIONS_BY_STATUS,
    money,
    order_status,
)


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🍽 Menyu"), KeyboardButton(text="🛒 Savat")],
            [KeyboardButton(text="🧾 Buyurtmalarim"), KeyboardButton(text="📅 Bron qilish")],
            [KeyboardButton(text="📊 Hisobot"), KeyboardButton(text="❓ Yordam")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Buyruq yoki tugmani tanlang",
    )


def categories_keyboard(categories: list[dict]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=category.get("name_ru") or category["name"], callback_data=f"menu:cat:{category['id']}")]
        for category in categories
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def items_keyboard(category_id: int, items: list[dict], currency: str) -> InlineKeyboardMarkup:
    rows = [
        [
            InlineKeyboardButton(
                text=f"➕ {item['name']} — {money(item['price'], currency)}",
                callback_data=f"cart:add:{item['id']}:{category_id}",
            )
        ]
        for item in items
    ]
    rows.append([InlineKeyboardButton(text="⬅️ Kategoriyalar", callback_data="menu:root")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def cart_keyboard(items: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for entry in items:
        item_id = entry["menu_item"]
        rows.append(
            [
                InlineKeyboardButton(text="➖", callback_data=f"cart:dec:{item_id}"),
                InlineKeyboardButton(text=f"{entry['name']} × {entry['quantity']}", callback_data="cart:noop"),
                InlineKeyboardButton(text="➕", callback_data=f"cart:inc:{item_id}"),
            ]
        )
    if items:
        rows.append([InlineKeyboardButton(text="✅ Buyurtma berish (olib ketish)", callback_data="cart:checkout")])
        rows.append([InlineKeyboardButton(text="🗑 Savatni tozalash", callback_data="cart:clear")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def orders_keyboard(orders: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for order in orders:
        if order["status"] in {"NEW", "ACCEPTED"}:
            rows.append(
                [
                    InlineKeyboardButton(
                        text=f"🚫 #{order['id']} bekor qilish",
                        callback_data=f"order:cancel:{order['id']}",
                    )
                ]
            )
        rows.append(
            [InlineKeyboardButton(text=f"🧾 #{order['id']} — {order_status(order['status'])}", callback_data=f"order:show:{order['id']}")]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def review_orders_keyboard(orders: list[dict]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"#{order['id']} — {money(order['total_amount'], 'UZS')}", callback_data=f"review:pick:{order['id']}")]
        for order in orders
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def review_rating_keyboard(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⭐" * rating, callback_data=f"review:rate:{order_id}:{rating}")
                for rating in (1, 2, 3, 4, 5)
            ]
        ]
    )


def tables_keyboard(tables: list[dict], date: str, start: str, end: str, guests: int) -> InlineKeyboardMarkup:
    rows = []
    for table in tables:
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"№{table['number']} · {table['capacity']} kishi",
                    callback_data=f"reserve:pick:{table['id']}:{date}:{start}:{end}:{guests}",
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def reservations_keyboard(reservations: list[dict]) -> InlineKeyboardMarkup:
    rows = []
    for reservation in reservations:
        if reservation["status"] in {"PENDING", "CONFIRMED"}:
            rows.append(
                [
                    InlineKeyboardButton(
                        text=f"🚫 #{reservation['id']} bekor qilish",
                        callback_data=f"res:cancel:{reservation['id']}",
                    )
                ]
            )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_order_keyboard(order: dict) -> InlineKeyboardMarkup:
    rows = []
    actions = order.get("available_actions") or []
    current_row = []
    for action in actions:
        if action not in ORDER_ACTION_LABELS:
            continue
        current_row.append(
            InlineKeyboardButton(
                text=ORDER_ACTION_LABELS[action],
                callback_data=f"adm:order:{action}:{order['id']}",
            )
        )
        if len(current_row) == 2:
            rows.append(current_row)
            current_row = []
    if current_row:
        rows.append(current_row)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_reservation_keyboard(reservation: dict) -> InlineKeyboardMarkup:
    rows = []
    row = []
    for action in RESERVATION_ACTIONS_BY_STATUS.get(reservation["status"], []):
        row.append(
            InlineKeyboardButton(
                text=RESERVATION_ACTION_LABELS.get(action, action),
                callback_data=f"adm:res:{action}:{reservation['id']}",
            )
        )
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return InlineKeyboardMarkup(inline_keyboard=rows)
