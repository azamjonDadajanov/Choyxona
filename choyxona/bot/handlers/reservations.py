"""Table reservations: availability, booking, listing and cancellation."""
from datetime import datetime

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import CallbackQuery, Message

from ..api import BackendAPI, BotAPIError
from ..formatters import format_reservation_short, reservation_status
from ..keyboards import reservations_keyboard, tables_keyboard

router = Router(name="reservations")

RESERVE_USAGE = (
    "📅 <b>Stol bron qilish</b>\n"
    "Foydalanish:\n<code>/reserve 2026-12-31 18:00 20:00 4</code>\n"
    "(sana, boshlanish, tugash, mehmonlar soni)"
)


def parse_reserve_args(args: str) -> tuple[str, str, str, int] | None:
    parts = args.split()
    if len(parts) < 4:
        return None
    date, start, end, guests = parts[:4]
    try:
        datetime.strptime(date, "%Y-%m-%d")
        datetime.strptime(start, "%H:%M")
        datetime.strptime(end, "%H:%M")
        guest_count = int(guests)
    except ValueError:
        return None
    if end <= start or guest_count < 1 or guest_count > 100:
        return None
    return date, start, end, guest_count


@router.message(Command("reserve"))
@router.message(F.text == "📅 Bron qilish")
async def cmd_reserve(message: Message, command: CommandObject, api: BackendAPI) -> None:
    parsed = parse_reserve_args((command.args or "").strip())
    if parsed is None:
        await message.answer(RESERVE_USAGE)
        return
    date, start, end, guests = parsed
    try:
        data = await api.tables(message.from_user.id, guests=guests)
    except BotAPIError as exc:
        await message.answer(f"⚠️ {exc.message}")
        return
    tables = data.get("tables", [])
    if not tables:
        await message.answer("❌ Bu vaqt uchun mos stollar topilmadi. Boshqa vaqt yoki mehmon sonini sinab ko‘ring.")
        return
    await message.answer(
        f"📅 {date} · {start}–{end} · {guests} kishi\n\nBo‘sh stolni tanlang:",
        reply_markup=tables_keyboard(tables, date, start, end, guests),
    )


@router.callback_query(F.data.startswith("reserve:pick:"))
async def cb_reserve_pick(callback: CallbackQuery, api: BackendAPI) -> None:
    parts = callback.data.split(":")
    # reserve:pick:<table_id>:<date>:<HH>:<MM>:<HH>:<MM>:<guests>
    if len(parts) != 9:
        await callback.answer("Noto‘g‘ri ma’lumot.", show_alert=True)
        return
    try:
        table_id = int(parts[2])
        date = parts[3]
        start = f"{parts[4]}:{parts[5]}"
        end = f"{parts[6]}:{parts[7]}"
        guests = int(parts[8])
    except ValueError:
        await callback.answer("Noto‘g‘ri ma’lumot.", show_alert=True)
        return
    telegram_id = callback.from_user.id
    try:
        me = await api.me(telegram_id)
        user = me.get("user", {})
        reservation = await api.create_reservation(
            telegram_id,
            {
                "table": table_id,
                "customer_name": user.get("full_name") or "Mehmon",
                "customer_phone": user.get("phone") or "—",
                "guests": guests,
                "date": date,
                "start_time": start,
                "end_time": end,
            },
        )
    except BotAPIError as exc:
        await callback.answer(exc.message, show_alert=True)
        return
    text = (
        "✅ <b>Bron so‘rovi yuborildi</b>\n\n"
        f"Bron: #{reservation['id']}\n"
        f"Sana: {reservation['date']} {reservation['start_time']}–{reservation['end_time']}\n"
        f"Stol: №{reservation['table_number']} · {reservation['guests']} kishi\n"
        f"Holat: {reservation_status(reservation['status'])}\n\n"
        "Holat: /reservations"
    )
    try:
        await callback.message.edit_text(text)
    except Exception:
        pass
    await callback.answer("Bron yuborildi")


@router.message(Command("reservations"))
async def cmd_reservations(message: Message, api: BackendAPI) -> None:
    try:
        data = await api.list_reservations(message.from_user.id)
    except BotAPIError as exc:
        await message.answer(f"⚠️ {exc.message}")
        return
    reservations = data.get("reservations", [])
    if not reservations:
        await message.answer("Sizda bronlar yo‘q. /reserve buyrug‘i bilan bron qiling.")
        return
    lines = ["📅 <b>Bronlarim</b>", ""] + [format_reservation_short(r) for r in reservations]
    await message.answer("\n".join(lines), reply_markup=reservations_keyboard(reservations))


async def _cancel_reservation(event: Message | CallbackQuery, api: BackendAPI, reservation_id: int) -> None:
    try:
        result = await api.cancel_reservation(event.from_user.id, reservation_id, "")
    except BotAPIError as exc:
        if hasattr(event, "data"):
            await event.answer(exc.message, show_alert=True)
        else:
            await event.answer(f"⚠️ {exc.message}")
        return
    text = f"🚫 Bron #{result.get('id', reservation_id)} bekor qilindi. Holat: {reservation_status(result.get('status', 'CANCELLED'))}"
    if hasattr(event, "data"):
        try:
            await event.message.edit_text(text)
        except Exception:
            pass
        await event.answer("Bekor qilindi")
    else:
        await event.answer(text)


@router.callback_query(F.data.startswith("res:cancel:"))
async def cb_res_cancel(callback: CallbackQuery, api: BackendAPI) -> None:
    await _cancel_reservation(callback, api, int(callback.data.split(":")[2]))


@router.message(Command("cancel_reservation"))
async def cmd_cancel_reservation(message: Message, command: CommandObject, api: BackendAPI) -> None:
    args = (command.args or "").strip()
    if not args.isdigit():
        await message.answer("Foydalanish: <code>/cancel_reservation &lt;bron id&gt;</code>")
        return
    await _cancel_reservation(message, api, int(args))
