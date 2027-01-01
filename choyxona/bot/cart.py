"""In-memory shopping cart for Telegram customers.

Carts live only for the lifetime of the bot process. They are keyed by the
Telegram user id and store a snapshot of menu item id, name and price so that
checkout does not need any extra round trip.
"""
from __future__ import annotations


class CartStore:
    def __init__(self) -> None:
        self._carts: dict[int, dict[int, dict]] = {}

    def add(self, telegram_id: int, item: dict, quantity: int = 1) -> dict:
        cart = self._carts.setdefault(telegram_id, {})
        item_id = int(item["id"])
        if item_id in cart:
            cart[item_id]["quantity"] = min(50, cart[item_id]["quantity"] + quantity)
        else:
            cart[item_id] = {
                "menu_item": item_id,
                "name": str(item.get("name") or item.get("name_ru") or f"#{item_id}"),
                "price": str(item.get("price") or "0"),
                "quantity": max(1, quantity),
            }
        return cart[item_id]

    def change_quantity(self, telegram_id: int, item_id: int, delta: int) -> dict | None:
        cart = self._carts.get(telegram_id)
        if not cart or int(item_id) not in cart:
            return None
        entry = cart[int(item_id)]
        entry["quantity"] += delta
        if entry["quantity"] <= 0:
            del cart[int(item_id)]
            return None
        return entry

    def remove(self, telegram_id: int, item_id: int) -> None:
        cart = self._carts.get(telegram_id)
        if cart:
            cart.pop(int(item_id), None)

    def clear(self, telegram_id: int) -> None:
        self._carts.pop(telegram_id, None)

    def items(self, telegram_id: int) -> list[dict]:
        return list(self._carts.get(telegram_id, {}).values())

    def count(self, telegram_id: int) -> int:
        return sum(entry["quantity"] for entry in self.items(telegram_id))

    def total(self, telegram_id: int) -> str:
        total = sum(float(entry["price"]) * entry["quantity"] for entry in self.items(telegram_id))
        return f"{total:.2f}"

    def order_items(self, telegram_id: int) -> list[dict]:
        return [
            {"menu_item": entry["menu_item"], "quantity": entry["quantity"], "comment": ""}
            for entry in self.items(telegram_id)
        ]
