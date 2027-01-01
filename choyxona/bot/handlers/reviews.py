"""Reviews: rate a served/completed order."""
from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from ..api import BackendAPI, BotAPIError
from ..formatters import money
from ..keyboards import review_orders_keyboard, review_rating_keyboard

router = Router(name="reviews")


@router.message(Command("review"))
async def cmd_review(message: Message, command: CommandObject, api: BackendAPI) -> None:
    args = (command.args or "").strip()
    if args:
        parts = args.split(maxsplit=2)
        try:
            order_id = int(parts[0])
            rating = int(parts[1])
        except (IndexError, ValueError):
            await message.answer("Foydalanish: <code>/review &lt;buyurtma id&gt; &lt;1-5&gt; [izoh]</code>")
            return
        if not 1 <= rating <= 5:
            await message.answer("Baho 1 dan 5 gacha bo‘lishi kerak.")
            return
        comment = parts[2] if len(parts) > 2 else ""
        try:
            await api.create_review(message.from_user.id, order_id, rating, comment)
        except BotAPIError as exc:
            await message.answer(f"⚠️ {exc.message}")
            return
        await message.answer("⭐ Rahmat! Fikringiz qabul qilindi.")
        return
    try:
        data = await api.list_orders(message.from_user.id)
        restaurant = await api.restaurant(message.from_user.id)
    except BotAPIError as exc:
        await message.answer(f"⚠️ {exc.message}")
        return
    orders = [o for o in data.get("orders", []) if o.get("status") in {"SERVED", "COMPLETED"}]
    if not orders:
        await message.answer("Baholash uchun yakunlangan buyurtmalar topilmadi.")
        return
    currency = restaurant.get("currency", "UZS")
    lines = ["⭐ <b>Qaysi buyurtmani baholaymiz?</b>", ""]
    for order in orders:
        lines.append(f"🧾 #{order['id']} · {order['created_at'][:10]} · {money(order['total_amount'], currency)}")
    await message.answer("\n".join(lines), reply_markup=review_orders_keyboard(orders))


@router.callback_query(F.data.startswith("review:pick:"))
async def cb_review_pick(callback: CallbackQuery) -> None:
    order_id = int(callback.data.split(":")[2])
    await callback.message.edit_text(
        f"⭐ Buyurtma #{order_id} uchun baho tanlang:", reply_markup=review_rating_keyboard(order_id)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("review:rate:"))
async def cb_review_rate(callback: CallbackQuery, api: BackendAPI) -> None:
    parts = callback.data.split(":")
    order_id = int(parts[2])
    rating = int(parts[3])
    try:
        await api.create_review(callback.from_user.id, order_id, rating, "")
    except BotAPIError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    try:
        await callback.message.edit_text(f"⭐ Rahmat! Buyurtma #{order_id} — {rating}/5 baho qabul qilindi.")
    except Exception:
        pass
    await callback.answer("Rahmat!")
