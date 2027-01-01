"""Customer orders: placing, listing, details and cancellation."""
from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from ..api import BackendAPI, BotAPIError
from ..cart import CartStore
from ..formatters import format_order_detail, format_order_short, money, order_status
from ..keyboards import orders_keyboard

router = Router(name="orders")


async def place_order_from_cart(event: Message | CallbackQuery, api: BackendAPI, cart: CartStore) -> None:
    telegram_id = event.from_user.id
    is_callback = hasattr(event, "data")

    async def reply(text: str, **kwargs):
        if is_callback:
            try:
                await event.message.edit_text(text, **kwargs)
            except Exception:
                pass
            await event.answer()
        else:
            await event.answer(text, **kwargs)

    items = cart.order_items(telegram_id)
    if not items:
        if is_callback:
            await event.answer("Savat bo‘sh. Avval /menu orqali taom tanlang.", show_alert=True)
        else:
            await event.answer("Savat bo‘sh. Avval /menu orqali taom tanlang.")
        return
    try:
        order = await api.create_order(telegram_id, items, order_type="TAKEAWAY")
        restaurant = await api.restaurant(telegram_id)
    except BotAPIError as exc:
        if is_callback:
            await event.answer(exc.message, show_alert=True)
        else:
            await event.answer(f"⚠️ {exc.message}")
        return
    cart.clear(telegram_id)
    currency = restaurant.get("currency", "UZS")
    await reply(
        f"✅ Buyurtma qabul qilindi!\n\n"
        f"Buyurtma: #{order['id']}\n"
        f"Holat: {order_status(order.get('status', 'NEW'))}\n"
        f"Jami: {money(order.get('total_amount', 0), currency)}\n\n"
        f"Holatni /order {order['id']} orqali kuzatib boring."
    )


@router.message(Command("order"))
async def cmd_order(message: Message, command: CommandObject, api: BackendAPI, cart: CartStore) -> None:
    args = (command.args or "").strip()
    if not args:
        await place_order_from_cart(message, api, cart)
        return
    try:
        order_id = int(args.split()[0])
    except ValueError:
        await message.answer("Foydalanish: <code>/order &lt;buyurtma id&gt;</code> yoki savatdan buyurtma berish uchun shunchaki /order.")
        return
    await _send_order_detail(message, api, order_id)


async def _send_order_detail(target: Message | CallbackQuery, api: BackendAPI, order_id: int) -> None:
    telegram_id = target.from_user.id
    try:
        order = await api.get_order(telegram_id, order_id)
        restaurant = await api.restaurant(telegram_id)
        text = format_order_detail(order, restaurant.get("currency", "UZS"))
    except BotAPIError as exc:
        if hasattr(target, "data"):
            await target.answer(exc.message, show_alert=True)
        else:
            await target.answer(f"⚠️ {exc.message}")
        return
    if hasattr(target, "data"):
        await target.message.edit_text(text)
        await target.answer()
    else:
        await target.answer(text)


@router.message(Command("orders"))
@router.message(F.text == "🧾 Buyurtmalarim")
async def cmd_orders(message: Message, api: BackendAPI) -> None:
    try:
        data = await api.list_orders(message.from_user.id)
        restaurant = await api.restaurant(message.from_user.id)
    except BotAPIError as exc:
        await message.answer(f"⚠️ {exc.message}")
        return
    orders = data.get("orders", [])
    if not orders:
        await message.answer("Sizda hali buyurtmalar yo‘q. /menu orqali boshlang.")
        return
    currency = restaurant.get("currency", "UZS")
    lines = ["🧾 <b>Oxirgi buyurtmalarim</b>", ""]
    lines += [format_order_short(order, currency) for order in orders]
    lines += ["", "Batafsil: /order &lt;id&gt; · Bekor qilish: /cancel &lt;id&gt;"]
    await message.answer("\n".join(lines), reply_markup=orders_keyboard(orders))


@router.callback_query(F.data.startswith("order:show:"))
async def cb_order_show(callback: CallbackQuery, api: BackendAPI) -> None:
    await _send_order_detail(callback, api, int(callback.data.split(":")[2]))


async def _cancel_order(event: Message | CallbackQuery, api: BackendAPI, order_id: int) -> None:
    telegram_id = event.from_user.id
    try:
        result = await api.cancel_order(telegram_id, order_id, "")
    except BotAPIError as exc:
        if hasattr(event, "data"):
            await event.answer(exc.message, show_alert=True)
        else:
            await event.answer(f"⚠️ {exc.message}")
        return
    text = f"🚫 Buyurtma #{result.get('id', order_id)} bekor qilindi. Holat: {order_status(result.get('status', 'CANCELLED'))}"
    if hasattr(event, "data"):
        try:
            await event.message.edit_text(text)
        except Exception:
            pass
        await event.answer("Bekor qilindi")
    else:
        await event.answer(text)


@router.callback_query(F.data.startswith("order:cancel:"))
async def cb_order_cancel(callback: CallbackQuery, api: BackendAPI) -> None:
    await _cancel_order(callback, api, int(callback.data.split(":")[2]))


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, command: CommandObject, api: BackendAPI) -> None:
    args = (command.args or "").strip()
    if not args.isdigit():
        await message.answer("Foydalanish: <code>/cancel &lt;buyurtma id&gt;</code>")
        return
    await _cancel_order(message, api, int(args))
