"""Basic commands: start, help, account linking and profile."""
from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from ..api import BackendAPI, BotAPIError
from ..formatters import HELP_TEXT
from ..keyboards import main_menu_keyboard

router = Router(name="common")


def _error(exc: BotAPIError) -> str:
    return f"⚠️ {exc.message}"


@router.message(Command("start"))
async def cmd_start(message: Message, api: BackendAPI) -> None:
    name = message.from_user.full_name or "mehmon"
    text = (
        f"Assalomu alaykum, {name}! 🍵\n\n"
        "Choyxona botiga xush kelibsiz.\n"
        "Menyu, buyurtma va stol bron qilish uchun quyidagi tugmalardan foydalaning.\n\n"
        "Telegram akkauntni saytdagi profil bilan bog‘lash uchun /link &lt;code&gt; buyrug‘ini yuboring."
    )
    try:
        me = await api.me(message.from_user.id)
        user = me.get("user", {})
        text = (
            f"Assalomu alaykum, {user.get('full_name') or name}! 🍵\n"
            f"Hisob: {user.get('email')} · {user.get('role_display') or user.get('role')}\n\n"
            "Buyruqlar ro‘yxati: /help"
        )
    except BotAPIError:
        pass
    await message.answer(text, reply_markup=main_menu_keyboard())


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT, reply_markup=main_menu_keyboard())


@router.message(Command("link"))
async def cmd_link(message: Message, command: CommandObject, api: BackendAPI) -> None:
    code = (command.args or "").strip()
    if not code:
        await message.answer(
            "Foydalanish: <code>/link ABC123</code>\n"
            "Kodni sayt profil bo‘limida «Telegram» tugmasi orqali oling."
        )
        return
    try:
        result = await api.link_account(code, message.from_user.id, message.from_user.username or "")
    except BotAPIError as exc:
        await message.answer(_error(exc))
        return
    user = result.get("user", {})
    await message.answer(
        f"✅ Telegram akkaunt bog‘landi!\nHisob: {user.get('email')} · {user.get('role_display') or user.get('role')}",
        reply_markup=main_menu_keyboard(),
    )


@router.message(Command("profile"))
async def cmd_profile(message: Message, api: BackendAPI) -> None:
    try:
        data = await api.me(message.from_user.id)
    except BotAPIError as exc:
        await message.answer(_error(exc))
        return
    user = data.get("user", {})
    await message.answer(
        "👤 <b>Profil</b>\n"
        f"Foydalanuvchi: {user.get('full_name') or '—'}\n"
        f"Email: {user.get('email') or '—'}\n"
        f"Telefon: {user.get('phone') or '—'}\n"
        f"Rol: {user.get('role_display') or user.get('role') or '—'}\n"
        f"Restoran: {user.get('restaurant') or '—'}"
    )


@router.message(Command("contact"))
async def cmd_contact(message: Message, api: BackendAPI) -> None:
    try:
        restaurant = await api.restaurant(message.from_user.id)
    except BotAPIError as exc:
        await message.answer(_error(exc))
        return
    hours = restaurant.get("working_hours") or {}
    await message.answer(
        f"📍 <b>{restaurant.get('name')}</b>\n"
        f"Manzil: {restaurant.get('address') or '—'}\n"
        f"Telefon: {restaurant.get('phone') or '—'}\n"
        f"Email: {restaurant.get('email') or '—'}\n"
        f"Ish vaqti: {hours.get('open', '—')} – {hours.get('close', '—')}\n"
        f"Holat: {'ochiq' if restaurant.get('is_open_now') else 'yopiq'}"
    )
