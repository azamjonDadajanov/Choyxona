"""Menu browsing and cart management."""
from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from ..api import BackendAPI, BotAPIError
from ..cart import CartStore
from ..formatters import MENU_TEXT, format_cart
from ..keyboards import cart_keyboard, categories_keyboard, items_keyboard

router = Router(name="menu")


def _find_item(categories: list[dict], item_id: int) -> tuple[dict | None, dict | None]:
    for category in categories:
        for item in category.get("items", []):
            if int(item["id"]) == int(item_id):
                return category, item
    return None, None


@router.message(Command("menu"))
@router.message(F.text == "🍽 Menyu")
async def cmd_menu(message: Message, api: BackendAPI) -> None:
    try:
        data = await api.menu(message.from_user.id)
    except BotAPIError as exc:
        await message.answer(f"⚠️ {exc.message}")
        return
    categories = data.get("categories", [])
    if not categories:
        await message.answer("Menyu hozircha bo‘sh.")
        return
    await message.answer(MENU_TEXT, reply_markup=categories_keyboard(categories))


@router.callback_query(F.data == "menu:root")
async def cb_menu_root(callback: CallbackQuery, api: BackendAPI) -> None:
    try:
        data = await api.menu(callback.from_user.id)
    except BotAPIError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    categories = data.get("categories", [])
    if not categories:
        await callback.answer("Menyu hozircha bo‘sh.", show_alert=True)
        return
    await callback.message.edit_text(MENU_TEXT, reply_markup=categories_keyboard(categories))
    await callback.answer()


@router.callback_query(F.data.startswith("menu:cat:"))
async def cb_menu_category(callback: CallbackQuery, api: BackendAPI) -> None:
    category_id = int(callback.data.split(":")[2])
    try:
        data = await api.menu(callback.from_user.id)
    except BotAPIError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    categories = data.get("categories", [])
    category = next((c for c in categories if int(c["id"]) == category_id), None)
    if category is None:
        await callback.answer("Kategoriya topilmadi.", show_alert=True)
        return
    name = category.get("name_ru") or category.get("name")
    items = category.get("items", [])
    text = f"<b>{name}</b>\n\nTaomni tanlab savatga qo‘shing:"
    await callback.message.edit_text(
        text, reply_markup=items_keyboard(category_id, items, data.get("currency", "UZS"))
    )
    await callback.answer()


def _cart_summary(cart: CartStore, telegram_id: int, currency: str = "UZS") -> str:
    return format_cart(cart.items(telegram_id), cart.total(telegram_id), currency)


async def _show_cart(callback: CallbackQuery, api: BackendAPI, cart: CartStore) -> None:
    telegram_id = callback.from_user.id
    try:
        restaurant = await api.restaurant(telegram_id)
        currency = restaurant.get("currency", "UZS")
    except BotAPIError:
        currency = "UZS"
    await callback.message.edit_text(
        _cart_summary(cart, telegram_id, currency),
        reply_markup=cart_keyboard(cart.items(telegram_id)),
    )


@router.message(Command("cart"))
@router.message(F.text == "🛒 Savat")
async def cmd_cart(message: Message, api: BackendAPI, cart: CartStore) -> None:
    telegram_id = message.from_user.id
    try:
        restaurant = await api.restaurant(telegram_id)
        currency = restaurant.get("currency", "UZS")
    except BotAPIError as exc:
        if exc.status_code in {401, 403}:
            await message.answer(f"⚠️ {exc.message}")
            return
        currency = "UZS"
    await message.answer(
        _cart_summary(cart, telegram_id, currency),
        reply_markup=cart_keyboard(cart.items(telegram_id)),
    )


@router.message(Command("clear"))
async def cmd_clear(message: Message, cart: CartStore) -> None:
    cart.clear(message.from_user.id)
    await message.answer("🗑 Savat tozalandi.")


@router.callback_query(F.data.startswith("cart:add:"))
async def cb_cart_add(callback: CallbackQuery, api: BackendAPI, cart: CartStore) -> None:
    parts = callback.data.split(":")
    item_id = int(parts[2])
    try:
        data = await api.menu(callback.from_user.id)
    except BotAPIError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    _, item = _find_item(data.get("categories", []), item_id)
    if item is None:
        await callback.answer("Taom topilmadi.", show_alert=True)
        return
    cart.add(callback.from_user.id, item, 1)
    await callback.answer(f"✅ {item['name']} savatga qo‘shildi ({cart.count(callback.from_user.id)} ta)")


@router.callback_query(F.data == "cart:noop")
async def cb_cart_noop(callback: CallbackQuery) -> None:
    await callback.answer()


@router.callback_query(F.data.startswith("cart:inc:"))
@router.callback_query(F.data.startswith("cart:dec:"))
async def cb_cart_change(callback: CallbackQuery, api: BackendAPI, cart: CartStore) -> None:
    _, action, item_id = callback.data.split(":")
    delta = 1 if action == "inc" else -1
    cart.change_quantity(callback.from_user.id, int(item_id), delta)
    await _show_cart(callback, api, cart)
    await callback.answer()


@router.callback_query(F.data == "cart:clear")
async def cb_cart_clear(callback: CallbackQuery, api: BackendAPI, cart: CartStore) -> None:
    cart.clear(callback.from_user.id)
    await _show_cart(callback, api, cart)
    await callback.answer("Savat tozalandi.")


@router.callback_query(F.data == "cart:checkout")
async def cb_cart_checkout(callback: CallbackQuery, api: BackendAPI, cart: CartStore) -> None:
    from .orders import place_order_from_cart

    await place_order_from_cart(callback, api, cart)
