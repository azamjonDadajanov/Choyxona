from bot.cart import CartStore
from bot.formatters import (
    format_admin_order,
    format_cart,
    format_low_stock,
    format_menu,
    format_order_detail,
    format_reservation_short,
    format_summary,
    money,
    order_status,
    reservation_status,
)
from bot.handlers.reservations import parse_reserve_args
from bot.keyboards import (
    admin_order_keyboard,
    admin_reservation_keyboard,
    cart_keyboard,
    categories_keyboard,
    items_keyboard,
    review_rating_keyboard,
    tables_keyboard,
)

PLOV = {"id": 1, "name": "Osh", "price": "32000"}
TEA = {"id": 2, "name": "Ko‘k choy", "price": "6000"}


def test_cart_adds_aggregates_and_totals():
    cart = CartStore()
    cart.add(1, PLOV)
    cart.add(1, PLOV, 2)
    cart.add(1, TEA)
    assert cart.count(1) == 4
    assert cart.total(1) == "102000.00"
    assert cart.order_items(1) == [
        {"menu_item": 1, "quantity": 3, "comment": ""},
        {"menu_item": 2, "quantity": 1, "comment": ""},
    ]


def test_cart_quantity_changes_remove_items_and_clear():
    cart = CartStore()
    cart.add(1, PLOV)
    cart.change_quantity(1, 1, 1)
    assert cart.items(1)[0]["quantity"] == 2
    assert cart.change_quantity(1, 1, -2) is None
    assert cart.items(1) == []
    cart.add(1, TEA)
    cart.clear(1)
    assert cart.count(1) == 0
    assert cart.order_items(2) == []


def test_carts_are_isolated_per_telegram_user():
    cart = CartStore()
    cart.add(1, PLOV)
    assert cart.count(2) == 0
    assert cart.items(1)[0]["name"] == "Osh"


def test_money_and_status_labels():
    assert money("32000", "UZS") == "32 000 UZS"
    assert money(1500.4, "UZS") == "1 500 UZS"
    assert money(None) == "0 UZS"
    assert order_status("PREPARING") == "Tayyorlanmoqda"
    assert order_status("UNKNOWN") == "UNKNOWN"
    assert reservation_status("CONFIRMED") == "Tasdiqlangan"


def test_menu_and_cart_formatters():
    assert "bo‘sh" in format_menu([], "UZS")
    text = format_menu(
        [{"id": 1, "name": "Osh", "items": [{"id": 1, "name": "Osh", "price": "32000", "prep_time_minutes": 25}]}],
        "UZS",
    )
    assert "Osh — 32 000 UZS (25 daq.)" in text
    assert "bo‘sh" in format_cart([], "0", "UZS")
    cart_text = format_cart([{"name": "Osh", "price": "32000", "quantity": 2}], "64000.00", "UZS")
    assert "Osh × 2 = 64 000 UZS" in cart_text
    assert "Jami: <b>64 000 UZS</b>" in cart_text


def test_order_detail_and_summary_formatters():
    detail = format_order_detail(
        {
            "id": 7,
            "status": "SERVED",
            "order_type": "DINE_IN",
            "order_type_display": "Dine in",
            "items": [{"name": "Osh", "quantity": 2, "line_total": "64000"}],
            "total_amount": "64000",
            "paid_amount": "0",
            "remaining_amount": "64000",
            "status_reason": "",
        },
        "UZS",
    )
    assert "Buyurtma #7" in detail and "Berildi" in detail and "64 000 UZS" in detail
    reservation = format_reservation_short(
        {"id": 3, "date": "2026-12-31", "start_time": "18:00", "end_time": "20:00", "table": 5, "guests": 4, "status": "PENDING"}
    )
    assert "#3" in reservation and "Kutilmoqda" in reservation
    admin_order = format_admin_order(
        {"id": 1, "status": "NEW", "customer_name": "Nodira", "customer_phone": "123", "table": "5", "items": ["2x Osh"], "total_amount": "64000", "order_type_display": "Dine in"},
        "UZS",
    )
    assert "Nodira" in admin_order and "Stol: №5" in admin_order
    summary = format_summary(
        {"date": "2026-12-31", "currency": "UZS", "revenue_net": "100000", "orders_total": 3, "orders_completed": 2, "orders_active": 1, "reservations_today": 2, "pending_reservations": 1, "low_stock_count": 0, "top_items": [{"name": "Osh", "quantity": 4}]}
    )
    assert "100 000 UZS" in summary and "Osh — 4 ta" in summary
    assert "yetarli" in format_low_stock([])
    low = format_low_stock([{"name": "Guruch", "available": "2.500", "min_stock": "5.000", "unit": "kg"}])
    assert "Guruch: 2.5 kg" in low


def test_parse_reserve_args():
    assert parse_reserve_args("2026-12-31 18:00 20:00 4") == ("2026-12-31", "18:00", "20:00", 4)
    assert parse_reserve_args("") is None
    assert parse_reserve_args("2026-12-31 18:00 20:00") is None
    assert parse_reserve_args("31-12-2026 18:00 20:00 4") is None
    assert parse_reserve_args("2026-12-31 20:00 18:00 4") is None
    assert parse_reserve_args("2026-12-31 18:00 20:00 0") is None
    assert parse_reserve_args("2026-12-31 18:00 20:00 abc") is None


def test_keyboards_build_expected_callbacks():
    cats = categories_keyboard([{"id": 5, "name": "Milliy taomlar"}])
    assert cats.inline_keyboard[0][0].callback_data == "menu:cat:5"
    items = items_keyboard(5, [PLOV], "UZS")
    assert items.inline_keyboard[0][0].callback_data == "cart:add:1:5"
    assert "32 000 UZS" in items.inline_keyboard[0][0].text
    assert items.inline_keyboard[-1][0].callback_data == "menu:root"
    cart_kb = cart_keyboard([{"menu_item": 1, "name": "Osh", "quantity": 2}])
    flat = [button.callback_data for row in cart_kb.inline_keyboard for button in row]
    assert "cart:dec:1" in flat and "cart:inc:1" in flat and "cart:checkout" in flat and "cart:clear" in flat
    assert cart_keyboard([]).inline_keyboard == []

    tables_kb = tables_keyboard([{"id": 3, "number": "5", "capacity": 6}], "2026-12-31", "18:00", "20:00", 4)
    assert tables_kb.inline_keyboard[0][0].callback_data == "reserve:pick:3:2026-12-31:18:00:20:00:4"

    rates = review_rating_keyboard(9)
    assert [b.callback_data for b in rates.inline_keyboard[0]] == [f"review:rate:9:{n}" for n in (1, 2, 3, 4, 5)]


def test_admin_keyboards_follow_available_actions_and_status():
    order_kb = admin_order_keyboard({"id": 4, "available_actions": ["accept", "reject"]})
    callbacks = [b.callback_data for row in order_kb.inline_keyboard for b in row]
    assert callbacks == ["adm:order:accept:4", "adm:order:reject:4"]
    assert admin_order_keyboard({"id": 4, "available_actions": []}).inline_keyboard == []

    pending = admin_reservation_keyboard({"id": 8, "status": "PENDING"})
    assert [b.callback_data for b in pending.inline_keyboard[0]] == ["adm:res:confirm:8", "adm:res:reject:8"]
    confirmed = admin_reservation_keyboard({"id": 8, "status": "CONFIRMED"})
    flat = [b.callback_data for row in confirmed.inline_keyboard for b in row]
    assert flat == ["adm:res:complete:8", "adm:res:no_show:8", "adm:res:cancel:8"]
    assert admin_reservation_keyboard({"id": 8, "status": "CANCELLED"}).inline_keyboard == []
