"""Staff commands: active orders, active reservations, daily summary, low stock."""
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from ..api import BackendAPI, BotAPIError
from ..formatters import (
    format_admin_order,
    format_admin_reservation,
    format_low_stock,
    format_summary,
    order_status,
    reservation_status,
)
from ..keyboards import admin_order_keyboard, admin_reservation_keyboard

router = Router(name="admin")

ADMIN_HELP = (
    "🛠 <b>Boshqaruv paneli</b>\n\n"
    "/orders_new — faol buyurtmalar (qabul qilish, tayyorlash, yakunlash)\n"
    "/reservations_new — faol bronlar (tasdiqlash, rad etish)\n"
    "/summary — bugungi hisobot\n"
    "/lowstock — kam qolgan ombor mahsulotlari"
)


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    await message.answer(ADMIN_HELP)


@router.message(Command("orders_new"))
async def cmd_orders_new(message: Message, api: BackendAPI) -> None:
    telegram_id = message.from_user.id
    try:
        data = await api.admin_orders(telegram_id, "ACTIVE")
        restaurant = await api.restaurant(telegram_id)
    except BotAPIError as exc:
        await message.answer(f"⚠️ {exc.message}")
        return
    orders = data.get("orders", [])
    if not orders:
        await message.answer("✅ Faol buyurtmalar yo‘q.")
        return
    currency = restaurant.get("currency", "UZS")
    for order in orders:
        keyboard = admin_order_keyboard(order)
        await message.answer(
            format_admin_order(order, currency),
            reply_markup=keyboard if keyboard.inline_keyboard else None,
        )


@router.callback_query(F.data.startswith("adm:order:"))
async def cb_admin_order(callback: CallbackQuery, api: BackendAPI) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Noto‘g‘ri ma’lumot.", show_alert=True)
        return
    action = parts[2]
    order_id = int(parts[3])
    try:
        result = await api.admin_order_transition(callback.from_user.id, order_id, action)
    except BotAPIError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    text = f"🔄 Buyurtma #{result.get('id', order_id)} — {order_status(result.get('status', ''))}"
    try:
        await callback.message.edit_text(text)
    except Exception:
        pass
    await callback.answer("Bajarildi")


@router.message(Command("reservations_new"))
async def cmd_reservations_new(message: Message, api: BackendAPI) -> None:
    try:
        data = await api.admin_reservations(message.from_user.id, "ACTIVE")
    except BotAPIError as exc:
        await message.answer(f"⚠️ {exc.message}")
        return
    reservations = data.get("reservations", [])
    if not reservations:
        await message.answer("✅ Faol bronlar yo‘q.")
        return
    for reservation in reservations:
        keyboard = admin_reservation_keyboard(reservation)
        await message.answer(
            format_admin_reservation(reservation),
            reply_markup=keyboard if keyboard.inline_keyboard else None,
        )


@router.callback_query(F.data.startswith("adm:res:"))
async def cb_admin_reservation(callback: CallbackQuery, api: BackendAPI) -> None:
    parts = callback.data.split(":")
    if len(parts) != 4:
        await callback.answer("Noto‘g‘ri ma’lumot.", show_alert=True)
        return
    action = parts[2]
    reservation_id = int(parts[3])
    try:
        result = await api.admin_reservation_transition(callback.from_user.id, reservation_id, action)
    except BotAPIError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    text = f"🔄 Bron #{result.get('id', reservation_id)} — {reservation_status(result.get('status', ''))}"
    try:
        await callback.message.edit_text(text)
    except Exception:
        pass
    await callback.answer("Bajarildi")


@router.message(Command("summary"))
@router.message(F.text == "📊 Hisobot")
async def cmd_summary(message: Message, api: BackendAPI) -> None:
    try:
        summary = await api.admin_summary(message.from_user.id)
    except BotAPIError as exc:
        await message.answer(f"⚠️ {exc.message}")
        return
    await message.answer(format_summary(summary))


@router.message(Command("lowstock"))
async def cmd_lowstock(message: Message, api: BackendAPI) -> None:
    try:
        data = await api.admin_low_stock(message.from_user.id)
    except BotAPIError as exc:
        await message.answer(f"⚠️ {exc.message}")
        return
    await message.answer(format_low_stock(data.get("items", [])))
