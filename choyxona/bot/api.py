"""HTTP client for the backend bot API.

The bot has no database access of its own: every read and write goes through
`/api/bot/` on the Django backend, authenticated with the shared `X-Bot-Token`
header plus the sender's `X-Telegram-Id`.
"""
from __future__ import annotations

from typing import Any

import httpx


class BotAPIError(Exception):
    """Raised when the backend rejects a request or cannot be reached."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _extract_error(response: httpx.Response) -> str:
    try:
        data = response.json()
    except Exception:
        return f"Server error ({response.status_code})."
    if isinstance(data, dict):
        detail = data.get("detail")
        if isinstance(detail, dict):
            detail = detail.get("detail") or "; ".join(f"{k}: {v}" for k, v in detail.items())
        if detail:
            return str(detail)
        errors = data.get("errors")
        if isinstance(errors, dict) and errors:
            parts = []
            for field, value in errors.items():
                parts.append(f"{field}: {value[0] if isinstance(value, list) else value}")
            return "; ".join(parts)
        if data:
            return "; ".join(f"{key}: {value}" for key, value in data.items())
    return f"Request failed ({response.status_code})."


class BackendAPI:
    def __init__(
        self,
        base_url: str,
        bot_api_key: str,
        timeout: float = 15.0,
        client: httpx.AsyncClient | None = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.bot_api_key = bot_api_key
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(base_url=self.base_url, timeout=timeout)

    async def close(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    def _headers(self, telegram_id: int | None = None) -> dict[str, str]:
        headers = {"X-Bot-Token": self.bot_api_key, "Accept": "application/json"}
        if telegram_id is not None:
            headers["X-Telegram-Id"] = str(telegram_id)
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        telegram_id: int | None = None,
        *,
        json: Any = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        clean_params = {k: v for k, v in (params or {}).items() if v is not None}
        try:
            response = await self._client.request(
                method,
                f"/{path.lstrip('/')}",
                headers=self._headers(telegram_id),
                json=json,
                params=clean_params or None,
            )
        except httpx.HTTPError:
            raise BotAPIError("Backend server is unavailable. Please try again later.")
        if response.status_code >= 400:
            raise BotAPIError(_extract_error(response), response.status_code)
        if not response.content:
            return {}
        try:
            return response.json()
        except ValueError:
            return {}

    # -- customer ---------------------------------------------------------
    async def link_account(self, code: str, telegram_id: int, username: str = "") -> dict:
        return await self._request(
            "POST", "link/", json={"code": code, "telegram_id": telegram_id, "username": username}
        )

    async def me(self, telegram_id: int) -> dict:
        return await self._request("GET", "me/", telegram_id)

    async def restaurant(self, telegram_id: int) -> dict:
        return await self._request("GET", "restaurant/", telegram_id)

    async def menu(self, telegram_id: int) -> dict:
        return await self._request("GET", "menu/", telegram_id)

    async def tables(self, telegram_id: int, guests: int | None = None) -> dict:
        return await self._request("GET", "tables/", telegram_id, params={"guests": guests or None})

    async def list_orders(self, telegram_id: int) -> dict:
        return await self._request("GET", "orders/", telegram_id)

    async def get_order(self, telegram_id: int, order_id: int) -> dict:
        return await self._request("GET", f"orders/{order_id}/", telegram_id)

    async def create_order(self, telegram_id: int, items: list[dict], order_type: str = "TAKEAWAY", comment: str = "") -> dict:
        return await self._request(
            "POST",
            "orders/",
            telegram_id,
            json={"order_type": order_type, "items": items, "comment": comment},
        )

    async def cancel_order(self, telegram_id: int, order_id: int, reason: str = "") -> dict:
        return await self._request("POST", f"orders/{order_id}/cancel/", telegram_id, json={"reason": reason})

    async def list_reservations(self, telegram_id: int) -> dict:
        return await self._request("GET", "reservations/", telegram_id)

    async def create_reservation(self, telegram_id: int, payload: dict) -> dict:
        return await self._request("POST", "reservations/", telegram_id, json=payload)

    async def cancel_reservation(self, telegram_id: int, reservation_id: int, reason: str = "") -> dict:
        return await self._request(
            "POST", f"reservations/{reservation_id}/cancel/", telegram_id, json={"reason": reason}
        )

    async def create_review(self, telegram_id: int, order_id: int, rating: int, comment: str = "") -> dict:
        return await self._request(
            "POST", "reviews/", telegram_id, json={"order": order_id, "rating": rating, "comment": comment}
        )

    # -- admin -------------------------------------------------------------
    async def admin_orders(self, telegram_id: int, status: str | None = "ACTIVE") -> dict:
        return await self._request("GET", "admin/orders/", telegram_id, params={"status": status})

    async def admin_order_transition(self, telegram_id: int, order_id: int, action: str, reason: str = "") -> dict:
        return await self._request(
            "POST", f"admin/orders/{order_id}/transition/", telegram_id, json={"action": action, "reason": reason}
        )

    async def admin_reservations(self, telegram_id: int, status: str | None = "ACTIVE") -> dict:
        return await self._request("GET", "admin/reservations/", telegram_id, params={"status": status})

    async def admin_reservation_transition(self, telegram_id: int, reservation_id: int, action: str, reason: str = "") -> dict:
        return await self._request(
            "POST",
            f"admin/reservations/{reservation_id}/transition/",
            telegram_id,
            json={"action": action, "reason": reason},
        )

    async def admin_summary(self, telegram_id: int) -> dict:
        return await self._request("GET", "admin/summary/", telegram_id)

    async def admin_low_stock(self, telegram_id: int) -> dict:
        return await self._request("GET", "admin/low-stock/", telegram_id)
