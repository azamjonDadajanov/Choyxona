import json

import httpx
import pytest

from bot.api import BackendAPI, BotAPIError

BASE = "http://testserver/api/bot"


def make_api(handler):
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url=BASE)
    return BackendAPI(BASE, "secret-key", client=client)


async def test_requests_include_auth_headers_and_telegram_id():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["path"] = request.url.path
        captured["query"] = dict(request.url.params)
        captured["headers"] = request.headers
        return httpx.Response(200, json={"orders": []})

    api = make_api(handler)
    data = await api.admin_orders(12345, "ACTIVE")
    assert data == {"orders": []}
    assert captured["method"] == "GET"
    assert captured["path"] == "/api/bot/admin/orders/"
    assert captured["query"] == {"status": "ACTIVE"}
    assert captured["headers"]["X-Bot-Token"] == "secret-key"
    assert captured["headers"]["X-Telegram-Id"] == "12345"


async def test_link_account_sends_code_and_telegram_identity():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["body"] = json.loads(request.content)
        captured["has_tg_header"] = "x-telegram-id" in request.headers
        return httpx.Response(200, json={"detail": "linked", "user": {"email": "a@b.uz"}})

    api = make_api(handler)
    result = await api.link_account("abc123", 777, "nodira")
    assert result["user"]["email"] == "a@b.uz"
    assert captured["body"] == {"code": "abc123", "telegram_id": 777, "username": "nodira"}
    assert captured["has_tg_header"] is False


async def test_create_order_payload():
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        captured["body"] = json.loads(request.content)
        return httpx.Response(201, json={"id": 5, "status": "NEW", "total_amount": "64000"})

    api = make_api(handler)
    items = [{"menu_item": 1, "quantity": 2, "comment": ""}]
    order = await api.create_order(777, items, order_type="TAKEAWAY", comment="Tez")
    assert order["id"] == 5
    assert captured["path"] == "/api/bot/orders/"
    assert captured["body"]["items"] == items
    assert captured["body"]["order_type"] == "TAKEAWAY"
    assert captured["body"]["comment"] == "Tez"


async def test_create_reservation_and_review_payloads():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.path, json.loads(request.content)))
        return httpx.Response(201, json={"id": 9, "status": "PENDING"})

    api = make_api(handler)
    payload = {
        "table": 3,
        "customer_name": "Nodira",
        "customer_phone": "+998901112233",
        "guests": 4,
        "date": "2026-12-31",
        "start_time": "18:00",
        "end_time": "20:00",
    }
    await api.create_reservation(777, payload)
    await api.create_review(777, 5, 5, "Juda mazali")
    assert seen[0] == ("/api/bot/reservations/", payload)
    assert seen[1] == ("/api/bot/reviews/", {"order": 5, "rating": 5, "comment": "Juda mazali"})


async def test_admin_transition_paths_and_payloads():
    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.url.path, json.loads(request.content)))
        return httpx.Response(200, json={"id": 11, "status": "ACCEPTED"})

    api = make_api(handler)
    await api.admin_order_transition(777, 11, "accept")
    await api.admin_reservation_transition(777, 4, "confirm")
    await api.cancel_order(777, 11, "")
    assert seen[0] == ("/api/bot/admin/orders/11/transition/", {"action": "accept", "reason": ""})
    assert seen[1] == ("/api/bot/admin/reservations/4/transition/", {"action": "confirm", "reason": ""})
    assert seen[2] == ("/api/bot/orders/11/cancel/", {"reason": ""})


async def test_backend_error_detail_is_parsed():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"detail": "You do not have permission for this action."})

    api = make_api(handler)
    with pytest.raises(BotAPIError) as exc_info:
        await api.admin_summary(777)
    assert exc_info.value.status_code == 403
    assert "permission" in exc_info.value.message


async def test_backend_field_errors_are_flattened():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"errors": {"phone": ["Enter a valid phone number."], "guests": "Too many"}})

    api = make_api(handler)
    with pytest.raises(BotAPIError) as exc_info:
        await api.create_reservation(777, {})
    assert "phone: Enter a valid phone number." in exc_info.value.message
    assert "guests: Too many" in exc_info.value.message


async def test_non_json_error_and_network_failure():
    def bad_gateway(request: httpx.Request) -> httpx.Response:
        return httpx.Response(502, text="<html>Bad Gateway</html>")

    api = make_api(bad_gateway)
    with pytest.raises(BotAPIError) as exc_info:
        await api.me(777)
    assert "502" in exc_info.value.message

    def network_error(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    api = make_api(network_error)
    with pytest.raises(BotAPIError) as exc_info:
        await api.me(777)
    assert "unavailable" in exc_info.value.message
