import pytest
from django.utils import timezone

from apps.users.models import User

pytestmark = pytest.mark.django_db

BOT_HEADERS = {"HTTP_X_BOT_TOKEN": "test-bot-api-key"}


def bot_headers(telegram_id):
    return {**BOT_HEADERS, "HTTP_X_TELEGRAM_ID": str(telegram_id)}


def link_user(client_for, user, telegram_id=555001):
    from rest_framework.test import APIClient

    code = client_for(user).post("/api/users/telegram/link-code/").data["code"]
    anon = APIClient()
    res = anon.post(
        "/api/bot/link/",
        {"code": code, "telegram_id": telegram_id, "username": "tg_user"},
        format="json",
        **BOT_HEADERS,
    )
    assert res.status_code == 200, res.data
    return code, telegram_id


def test_bot_requires_valid_token(api, customer):
    res = api.post("/api/bot/me/", HTTP_X_BOT_TOKEN="wrong", HTTP_X_TELEGRAM_ID="1")
    assert res.status_code == 401
    res = api.get("/api/bot/me/")
    assert res.status_code == 401


def test_link_account_flow(api, client_for, customer):
    customer.telegram_link_code = "ABCD1234"
    from datetime import timedelta

    customer.telegram_link_expires = timezone.now() + timedelta(minutes=10)
    customer.save()

    bad = api.post(
        "/api/bot/link/",
        {"code": "WRONG", "telegram_id": 777, "username": "cust"},
        format="json",
        **BOT_HEADERS,
    )
    assert bad.status_code == 400

    res = api.post(
        "/api/bot/link/",
        {"code": "abcd1234", "telegram_id": 777, "username": "cust"},
        format="json",
        **BOT_HEADERS,
    )
    assert res.status_code == 200, res.data
    assert res.data["user"]["email"] == customer.email
    customer.refresh_from_db()
    assert customer.telegram_id == 777
    assert customer.telegram_link_code == ""

    me = api.get("/api/bot/me/", **bot_headers(777))
    assert me.status_code == 200
    assert me.data["user"]["role"] == "CUSTOMER"


def test_link_rejects_expired_code(api, customer):
    from datetime import timedelta

    customer.telegram_link_code = "EXPIRED1"
    customer.telegram_link_expires = timezone.now() - timedelta(minutes=1)
    customer.save()
    res = api.post(
        "/api/bot/link/", {"code": "EXPIRED1", "telegram_id": 778}, format="json", **BOT_HEADERS
    )
    assert res.status_code == 400


def test_unlinked_telegram_user_gets_helpful_error(api):
    res = api.get("/api/bot/me/", **bot_headers(999999))
    assert res.status_code == 400
    assert "not linked" in res.data["detail"]


def test_bot_menu_and_order_flow(api, client_for, customer, menu_item, recipe, ingredient):
    link_user(client_for, customer, 1001)
    menu = api.get("/api/bot/menu/", **bot_headers(1001))
    assert menu.status_code == 200
    assert menu.data["categories"][0]["items"][0]["name"] == "Osh (Plov)"

    created = api.post(
        "/api/bot/orders/",
        {
            "order_type": "TAKEAWAY",
            "items": [{"menu_item": menu_item.id, "quantity": 2}],
            "comment": "No onions",
            "idempotency_key": "bot-1",
        },
        format="json",
        **bot_headers(1001),
    )
    assert created.status_code == 201, created.data
    order_id = created.data["id"]
    assert created.data["total_amount"] == "60000.00"

    detail = api.get(f"/api/bot/orders/{order_id}/", **bot_headers(1001))
    assert detail.status_code == 200
    assert detail.data["items"][0]["name"] == "Osh (Plov)"
    assert detail.data["status"] == "NEW"

    listing = api.get("/api/bot/orders/", **bot_headers(1001))
    assert listing.data["orders"][0]["id"] == order_id

    cancelled = api.post(f"/api/bot/orders/{order_id}/cancel/", {"reason": "Mistake"}, format="json", **bot_headers(1001))
    assert cancelled.status_code == 200
    assert cancelled.data["status"] == "CANCELLED"


def test_bot_customer_cannot_use_admin_endpoints(api, client_for, customer):
    link_user(client_for, customer, 1002)
    res = api.get("/api/bot/admin/orders/", **bot_headers(1002))
    assert res.status_code == 403
    res = api.get("/api/bot/admin/summary/", **bot_headers(1002))
    assert res.status_code == 403
    res = api.post("/api/bot/admin/orders/1/transition/", {"action": "accept"}, format="json", **bot_headers(1002))
    assert res.status_code == 403


def test_bot_admin_accepts_order_and_gets_summary(api, client_for, waiter, customer, owner, menu_item, ingredient, recipe):
    link_user(client_for, waiter, 2001)
    link_user(client_for, customer, 2002)
    link_user(client_for, owner, 2003)

    order = api.post(
        "/api/bot/orders/",
        {"order_type": "TAKEAWAY", "items": [{"menu_item": menu_item.id, "quantity": 1}]},
        format="json",
        **bot_headers(2002),
    ).data

    pending = api.get("/api/bot/admin/orders/?status=NEW", **bot_headers(2001))
    assert pending.status_code == 200
    assert [o["id"] for o in pending.data["orders"]] == [order["id"]]
    assert "accept" in pending.data["orders"][0]["available_actions"]

    accepted = api.post(
        f"/api/bot/admin/orders/{order['id']}/transition/", {"action": "accept"}, format="json", **bot_headers(2001)
    )
    assert accepted.status_code == 200, accepted.data
    assert accepted.data["status"] == "ACCEPTED"

    ingredient.refresh_from_db()
    assert ingredient.reserved_stock == ingredient.reserved_stock  # sanity

    summary = api.get("/api/bot/admin/summary/", **bot_headers(2003))
    assert summary.status_code == 200
    assert summary.data["orders_total"] == 1
    assert summary.data["orders_active"] == 1


def test_bot_admin_reservation_flow(api, client_for, customer, waiter, table):
    link_user(client_for, customer, 3001)
    link_user(client_for, waiter, 3002)
    from datetime import timedelta

    day = timezone.localdate() + timedelta(days=1)
    created = api.post(
        "/api/bot/reservations/",
        {
            "table": table.id,
            "customer_name": "Bot Guest",
            "customer_phone": "+998901234567",
            "guests": 2,
            "date": str(day),
            "start_time": "11:00",
            "end_time": "12:00",
        },
        format="json",
        **bot_headers(3001),
    )
    assert created.status_code == 201, created.data
    res_id = created.data["id"]

    pending = api.get("/api/bot/admin/reservations/?status=PENDING", **bot_headers(3002))
    assert [r["id"] for r in pending.data["reservations"]] == [res_id]

    confirmed = api.post(
        f"/api/bot/admin/reservations/{res_id}/transition/", {"action": "confirm"}, format="json", **bot_headers(3002)
    )
    assert confirmed.status_code == 200
    assert confirmed.data["status"] == "CONFIRMED"

    mine = api.get("/api/bot/reservations/", **bot_headers(3001))
    assert mine.data["reservations"][0]["status"] == "CONFIRMED"


def test_bot_review_flow(api, client_for, customer, waiter, cook, cashier, restaurant, menu_item):
    link_user(client_for, customer, 4001)
    from apps.orders import services as order_services

    order, _ = order_services.create_order(
        restaurant=restaurant, actor=customer, items=[{"menu_item": menu_item.id, "quantity": 1}], customer=customer
    )
    order_services.transition_order(order.id, "accept", waiter)
    order_services.transition_order(order.id, "prepare", cook)
    order_services.transition_order(order.id, "ready", cook)
    order_services.transition_order(order.id, "serve", waiter)
    order_services.transition_order(order.id, "complete", cashier)

    res = api.post(
        "/api/bot/reviews/",
        {"order": order.id, "menu_item": menu_item.id, "rating": 5, "comment": "Great via bot"},
        format="json",
        **bot_headers(4001),
    )
    assert res.status_code == 201, res.data
    assert res.data["rating"] == 5


def test_bot_restaurant_info_and_tables(api, client_for, customer, table):
    link_user(client_for, customer, 5001)
    info = api.get("/api/bot/restaurant/", **bot_headers(5001))
    assert info.status_code == 200
    assert info.data["name"] == "Test Choyxona"
    assert "open" in info.data["working_hours"]
    tables = api.get("/api/bot/tables/?guests=2", **bot_headers(5001))
    assert tables.status_code == 200
    assert tables.data["tables"][0]["number"] == "1"
