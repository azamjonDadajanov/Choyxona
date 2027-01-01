from types import SimpleNamespace
from unittest.mock import AsyncMock

from bot.api import BotAPIError
from bot.cart import CartStore
from bot.handlers import admin, common, menu, orders, reservations, reviews

MENU_DATA = {
    "currency": "UZS",
    "categories": [
        {"id": 1, "name": "Milliy taomlar", "items": [{"id": 10, "name": "Osh", "price": "32000"}]},
    ],
}


def make_message(text="", user_id=101, username="nodira", full_name="Nodira"):
    message = SimpleNamespace(
        text=text,
        from_user=SimpleNamespace(id=user_id, username=username, full_name=full_name),
        answer=AsyncMock(),
    )
    return message


def make_callback(data, user_id=101, username="nodira"):
    callback = SimpleNamespace(
        data=data,
        from_user=SimpleNamespace(id=user_id, username=username, full_name="Nodira"),
        message=SimpleNamespace(edit_text=AsyncMock()),
        answer=AsyncMock(),
    )
    return callback


def make_api(**methods):
    api = AsyncMock()
    for name, value in methods.items():
        if isinstance(value, Exception):
            getattr(api, name).side_effect = value
        else:
            getattr(api, name).return_value = value
    return api


# -- account linking -------------------------------------------------------

async def test_link_without_code_shows_usage():
    message = make_message("/link")
    api = make_api()
    await common.cmd_link(message, SimpleNamespace(args=None), api)
    api.link_account.assert_not_called()
    assert "/link" in message.answer.call_args.args[0]


async def test_link_success_calls_backend():
    message = make_message("/link ABC123")
    api = make_api(link_account={"detail": "linked", "user": {"email": "n@choyxona.uz", "role_display": "Mijoz"}})
    await common.cmd_link(message, SimpleNamespace(args="ABC123"), api)
    api.link_account.assert_awaited_once_with("ABC123", 101, "nodira")
    text = message.answer.call_args.args[0]
    assert "bog‘landi" in text and "n@choyxona.uz" in text
    assert message.answer.call_args.kwargs.get("reply_markup") is not None


async def test_link_error_is_reported_to_user():
    message = make_message("/link BAD")
    api = make_api(link_account=BotAPIError("The link code is invalid or expired.", 400))
    await common.cmd_link(message, SimpleNamespace(args="bad"), api)
    assert "invalid or expired" in message.answer.call_args.args[0]


# -- menu and cart ---------------------------------------------------------

async def test_menu_lists_categories_with_keyboard():
    message = make_message("/menu")
    api = make_api(menu=MENU_DATA)
    await menu.cmd_menu(message, api)
    api.menu.assert_awaited_once_with(101)
    assert message.answer.call_args.args[0] == "🍽 <b>Menyu</b>\nKategoriyani tanlang:"
    keyboard = message.answer.call_args.kwargs["reply_markup"]
    assert keyboard.inline_keyboard[0][0].callback_data == "menu:cat:1"


async def test_menu_empty_message():
    message = make_message("/menu")
    api = make_api(menu={"categories": [], "currency": "UZS"})
    await menu.cmd_menu(message, api)
    assert "bo‘sh" in message.answer.call_args.args[0]


async def test_category_callback_shows_items():
    callback = make_callback("menu:cat:1")
    api = make_api(menu=MENU_DATA)
    await menu.cb_menu_category(callback, api)
    callback.message.edit_text.assert_awaited_once()
    keyboard = callback.message.edit_text.call_args.kwargs["reply_markup"]
    assert keyboard.inline_keyboard[0][0].callback_data == "cart:add:10:1"
    callback.answer.assert_awaited_once()


async def test_add_to_cart_callback_uses_menu_item_snapshot():
    cart = CartStore()
    callback = make_callback("cart:add:10:1")
    api = make_api(menu=MENU_DATA)
    await menu.cb_cart_add(callback, api, cart)
    assert cart.count(101) == 1
    assert cart.items(101)[0] == {"menu_item": 10, "name": "Osh", "price": "32000", "quantity": 1}
    assert "Osh" in callback.answer.call_args.args[0]


async def test_cart_change_and_clear_callbacks():
    cart = CartStore()
    cart.add(101, {"id": 10, "name": "Osh", "price": "32000"}, 1)
    api = make_api(restaurant={"currency": "UZS"})

    inc = make_callback("cart:inc:10")
    await menu.cb_cart_change(inc, api, cart)
    assert cart.count(101) == 2
    assert "Jami: <b>64 000 UZS</b>" in inc.message.edit_text.call_args.args[0]

    dec = make_callback("cart:dec:10")
    await menu.cb_cart_change(dec, api, cart)
    assert cart.count(101) == 1

    clear = make_callback("cart:clear")
    await menu.cb_cart_clear(clear, api, cart)
    assert cart.count(101) == 0
    assert "bo‘sh" in clear.message.edit_text.call_args.args[0]


async def test_checkout_from_callback_creates_takeaway_order_and_clears_cart():
    cart = CartStore()
    cart.add(101, {"id": 10, "name": "Osh", "price": "32000"}, 2)
    api = make_api(
        create_order={"id": 15, "status": "NEW", "total_amount": "64000"},
        restaurant={"currency": "UZS"},
    )
    callback = make_callback("cart:checkout")
    await menu.cb_cart_checkout(callback, api, cart)
    api.create_order.assert_awaited_once_with(101, [{"menu_item": 10, "quantity": 2, "comment": ""}], order_type="TAKEAWAY")
    assert cart.count(101) == 0
    text = callback.message.edit_text.call_args.args[0]
    assert "#15" in text and "64 000 UZS" in text


async def test_checkout_with_empty_cart_warns_user():
    cart = CartStore()
    api = make_api()
    callback = make_callback("cart:checkout")
    await menu.cb_cart_checkout(callback, api, cart)
    api.create_order.assert_not_awaited()
    assert callback.answer.call_args.kwargs.get("show_alert") is True


async def test_order_command_from_message_places_order():
    cart = CartStore()
    cart.add(101, {"id": 10, "name": "Osh", "price": "32000"}, 1)
    api = make_api(
        create_order={"id": 16, "status": "NEW", "total_amount": "32000"},
        restaurant={"currency": "UZS"},
    )
    message = make_message("/order")
    await orders.cmd_order(message, SimpleNamespace(args=None), api, cart)
    assert "#16" in message.answer.call_args.args[0]
    assert cart.count(101) == 0


# -- orders ----------------------------------------------------------------

async def test_orders_list_and_cancel_callback():
    api = make_api(
        list_orders={
            "orders": [
                {"id": 1, "status": "NEW", "total_amount": "32000", "order_type": "TAKEAWAY", "items": ["1x Osh"]},
                {"id": 2, "status": "COMPLETED", "total_amount": "50000", "order_type": "DINE_IN", "items": []},
            ]
        },
        restaurant={"currency": "UZS"},
        cancel_order={"id": 1, "status": "CANCELLED"},
    )
    message = make_message("/orders")
    await orders.cmd_orders(message, api)
    text = message.answer.call_args.args[0]
    assert "#1" in text and "#2" in text
    keyboard = message.answer.call_args.kwargs["reply_markup"]
    callbacks = [b.callback_data for row in keyboard.inline_keyboard for b in row]
    assert "order:cancel:1" in callbacks
    assert "order:cancel:2" not in callbacks

    callback = make_callback("order:cancel:1")
    await orders.cb_order_cancel(callback, api)
    api.cancel_order.assert_awaited_once_with(101, 1, "")
    assert "bekor qilindi" in callback.message.edit_text.call_args.args[0]


async def test_order_detail_requires_numeric_id():
    message = make_message("/order abc")
    api = make_api()
    await orders.cmd_order(message, SimpleNamespace(args="abc"), api, CartStore())
    api.get_order.assert_not_awaited()
    assert "/order" in message.answer.call_args.args[0]


async def test_order_detail_shows_items():
    api = make_api(
        get_order={
            "id": 7,
            "status": "PREPARING",
            "order_type": "TAKEAWAY",
            "items": [{"name": "Osh", "quantity": 2, "unit_price": "32000", "line_total": "64000"}],
            "total_amount": "64000",
            "paid_amount": "0",
            "remaining_amount": "64000",
            "status_reason": "",
        },
        restaurant={"currency": "UZS"},
    )
    message = make_message("/order 7")
    await orders.cmd_order(message, SimpleNamespace(args="7"), api, CartStore())
    text = message.answer.call_args.args[0]
    assert "Buyurtma #7" in text and "2 × Osh = 64 000 UZS" in text


# -- reservations ----------------------------------------------------------

async def test_reserve_without_valid_args_shows_usage():
    message = make_message("/reserve")
    api = make_api()
    await reservations.cmd_reserve(message, SimpleNamespace(args=None), api)
    api.tables.assert_not_awaited()
    assert "/reserve 2026-12-31 18:00 20:00 4" in message.answer.call_args.args[0]


async def test_reserve_lists_available_tables():
    message = make_message("/reserve 2026-12-31 18:00 20:00 4")
    api = make_api(tables={"tables": [{"id": 3, "number": "5", "capacity": 6, "table_type": "VIP"}]})
    await reservations.cmd_reserve(message, SimpleNamespace(args="2026-12-31 18:00 20:00 4"), api)
    api.tables.assert_awaited_once_with(101, guests=4)
    keyboard = message.answer.call_args.kwargs["reply_markup"]
    assert keyboard.inline_keyboard[0][0].callback_data == "reserve:pick:3:2026-12-31:18:00:20:00:4"


async def test_reserve_pick_creates_reservation():
    callback = make_callback("reserve:pick:3:2026-12-31:18:00:20:00:4")
    api = make_api(
        me={"user": {"full_name": "Nodira", "phone": "+998901112233"}},
        create_reservation={
            "id": 9,
            "status": "PENDING",
            "date": "2026-12-31",
            "start_time": "18:00",
            "end_time": "20:00",
            "table_number": "5",
            "guests": 4,
        },
    )
    await reservations.cb_reserve_pick(callback, api)
    api.create_reservation.assert_awaited_once_with(
        101,
        {
            "table": 3,
            "customer_name": "Nodira",
            "customer_phone": "+998901112233",
            "guests": 4,
            "date": "2026-12-31",
            "start_time": "18:00",
            "end_time": "20:00",
        },
    )
    text = callback.message.edit_text.call_args.args[0]
    assert "#9" in text and "Kutilmoqda" in text
    callback.answer.assert_awaited_once()


async def test_reserve_pick_reports_conflict():
    callback = make_callback("reserve:pick:3:2026-12-31:18:00:20:00:4")
    api = make_api(
        me={"user": {"full_name": "Nodira", "phone": "+998901112233"}},
        create_reservation=BotAPIError("This table is already reserved for the selected time.", 400),
    )
    await reservations.cb_reserve_pick(callback, api)
    callback.message.edit_text.assert_not_awaited()
    assert callback.answer.call_args.kwargs.get("show_alert") is True
    assert "already reserved" in callback.answer.call_args.args[0]


async def test_reservation_cancel_callback():
    callback = make_callback("res:cancel:9")
    api = make_api(cancel_reservation={"id": 9, "status": "CANCELLED"})
    await reservations.cb_res_cancel(callback, api)
    api.cancel_reservation.assert_awaited_once_with(101, 9, "")
    assert "bekor qilindi" in callback.message.edit_text.call_args.args[0]


# -- reviews ---------------------------------------------------------------

async def test_review_with_args_creates_review():
    message = make_message("/review 5 4 Juda mazali")
    api = make_api(create_review={"id": 1})
    await reviews.cmd_review(message, SimpleNamespace(args="5 4 Juda mazali"), api)
    api.create_review.assert_awaited_once_with(101, 5, 4, "Juda mazali")
    assert "Rahmat" in message.answer.call_args.args[0]


async def test_review_rejects_out_of_range_rating():
    message = make_message("/review 5 9")
    api = make_api()
    await reviews.cmd_review(message, SimpleNamespace(args="5 9"), api)
    api.create_review.assert_not_awaited()
    assert "1 dan 5" in message.answer.call_args.args[0]


async def test_review_without_args_lists_completed_orders():
    message = make_message("/review")
    api = make_api(
        list_orders={
            "orders": [
                {"id": 5, "status": "COMPLETED", "total_amount": "64000", "created_at": "2026-12-31T10:00:00"},
                {"id": 6, "status": "PREPARING", "total_amount": "32000", "created_at": "2026-12-31T11:00:00"},
            ]
        },
        restaurant={"currency": "UZS"},
    )
    await reviews.cmd_review(message, SimpleNamespace(args=None), api)
    keyboard = message.answer.call_args.kwargs["reply_markup"]
    callbacks = [b.callback_data for row in keyboard.inline_keyboard for b in row]
    assert callbacks == ["review:pick:5"]


async def test_review_rate_callback_creates_review():
    callback = make_callback("review:rate:5:5")
    api = make_api(create_review={"id": 2})
    await reviews.cb_review_rate(callback, api)
    api.create_review.assert_awaited_once_with(101, 5, 5, "")
    assert "5/5" in callback.message.edit_text.call_args.args[0]


# -- admin -----------------------------------------------------------------

async def test_orders_new_sends_keyboard_per_order_and_handles_empty():
    api = make_api(
        admin_orders={
            "orders": [
                {
                    "id": 11,
                    "status": "NEW",
                    "customer_name": "Nodira",
                    "customer_phone": "123",
                    "order_type_display": "Dine in",
                    "items": ["2x Osh"],
                    "total_amount": "64000",
                    "available_actions": ["accept", "reject"],
                }
            ]
        },
        restaurant={"currency": "UZS"},
    )
    message = make_message("/orders_new")
    await admin.cmd_orders_new(message, api)
    api.admin_orders.assert_awaited_once_with(101, "ACTIVE")
    assert "Buyurtma #11" in message.answer.call_args.args[0]
    keyboard = message.answer.call_args.kwargs["reply_markup"]
    assert [b.callback_data for b in keyboard.inline_keyboard[0]] == ["adm:order:accept:11", "adm:order:reject:11"]

    empty_api = make_api(admin_orders={"orders": []}, restaurant={"currency": "UZS"})
    empty_message = make_message("/orders_new")
    await admin.cmd_orders_new(empty_message, empty_api)
    assert "yo‘q" in empty_message.answer.call_args.args[0]


async def test_admin_order_callback_transitions_and_reports_errors():
    callback = make_callback("adm:order:accept:11")
    api = make_api(admin_order_transition={"id": 11, "status": "ACCEPTED", "status_display": "Accepted"})
    await admin.cb_admin_order(callback, api)
    api.admin_order_transition.assert_awaited_once_with(101, 11, "accept")
    assert "Qabul qilindi" in callback.message.edit_text.call_args.args[0]

    denied = make_callback("adm:order:accept:11")
    denied_api = make_api(admin_order_transition=BotAPIError("You do not have permission for this action.", 403))
    await admin.cb_admin_order(denied, denied_api)
    denied.message.edit_text.assert_not_awaited()
    assert denied.answer.call_args.kwargs.get("show_alert") is True


async def test_admin_reservations_new_and_callback():
    api = make_api(
        admin_reservations={
            "reservations": [
                {"id": 8, "status": "PENDING", "customer_name": "Nodira", "customer_phone": "123", "date": "2026-12-31", "start_time": "18:00", "end_time": "20:00", "table": "5", "guests": 4}
            ]
        }
    )
    message = make_message("/reservations_new")
    await admin.cmd_reservations_new(message, api)
    keyboard = message.answer.call_args.kwargs["reply_markup"]
    assert [b.callback_data for b in keyboard.inline_keyboard[0]] == ["adm:res:confirm:8", "adm:res:reject:8"]

    callback = make_callback("adm:res:confirm:8")
    confirm_api = make_api(admin_reservation_transition={"id": 8, "status": "CONFIRMED"})
    await admin.cb_admin_reservation(callback, confirm_api)
    confirm_api.admin_reservation_transition.assert_awaited_once_with(101, 8, "confirm")
    assert "Tasdiqlangan" in callback.message.edit_text.call_args.args[0]


async def test_summary_and_lowstock_commands():
    api = make_api(
        admin_summary={
            "date": "2026-12-31",
            "currency": "UZS",
            "revenue_net": "100000",
            "orders_total": 3,
            "orders_completed": 2,
            "orders_active": 1,
            "reservations_today": 1,
            "pending_reservations": 1,
            "low_stock_count": 1,
            "top_items": [{"name": "Osh", "quantity": 4}],
        },
        admin_low_stock={"items": [{"id": 1, "name": "Guruch", "available": "2.000", "min_stock": "5.000", "unit": "kg"}]},
    )
    summary_message = make_message("/summary")
    await admin.cmd_summary(summary_message, api)
    assert "100 000 UZS" in summary_message.answer.call_args.args[0]

    low_message = make_message("/lowstock")
    await admin.cmd_lowstock(low_message, api)
    assert "Guruch" in low_message.answer.call_args.args[0]

    denied_api = make_api(admin_low_stock=BotAPIError("You do not have permission for this action.", 403))
    denied_message = make_message("/lowstock")
    await admin.cmd_lowstock(denied_message, denied_api)
    assert "permission" in denied_message.answer.call_args.args[0]
