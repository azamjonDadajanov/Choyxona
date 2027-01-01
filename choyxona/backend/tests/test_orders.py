from decimal import Decimal
from datetime import timedelta

import pytest
from django.utils import timezone

from apps.orders.models import Order, OrderStatusHistory
from apps.recipes.models import StockReservation
from apps.warehouse.models import Ingredient, StockMovement

pytestmark = pytest.mark.django_db


def create_order(client, menu_item, quantity=2, **extra):
    payload = {
        "order_type": "TAKEAWAY",
        "items": [{"menu_item": menu_item.id, "quantity": quantity}],
        "idempotency_key": extra.pop("idempotency_key", ""),
    }
    payload.update(extra)
    return client.post("/api/orders/", payload, format="json")


def test_order_prices_are_calculated_on_server(client_for, customer, menu_item):
    client = client_for(customer)
    res = create_order(client, menu_item, 2, total_amount="1")
    assert res.status_code == 201, res.data
    assert Decimal(res.data["total_amount"]) == Decimal("60000.00")
    assert Decimal(res.data["items"][0]["unit_price"]) == Decimal("30000.00")
    assert res.data["status"] == "NEW"
    assert res.data["customer"] == customer.id


def test_order_idempotency_prevents_duplicates(client_for, customer, menu_item):
    client = client_for(customer)
    first = create_order(client, menu_item, 1, idempotency_key="abc-123")
    second = create_order(client, menu_item, 1, idempotency_key="abc-123")
    assert first.status_code == 201
    assert second.status_code == 200
    assert first.data["id"] == second.data["id"]
    assert Order.objects.count() == 1


def test_empty_order_rejected(client_for, customer):
    res = client_for(customer).post("/api/orders/", {"order_type": "TAKEAWAY", "items": []}, format="json")
    assert res.status_code == 400


def test_invalid_item_or_quantity_rejected(client_for, customer, menu_item):
    client = client_for(customer)
    assert create_order(client, menu_item, 0).status_code == 400
    res = client.post(
        "/api/orders/",
        {"order_type": "TAKEAWAY", "items": [{"menu_item": 999999, "quantity": 1}]},
        format="json",
    )
    assert res.status_code == 400


def test_preorder_requires_future_time(client_for, customer, menu_item):
    client = client_for(customer)
    assert create_order(client, menu_item, 1, order_type="PREORDER").status_code == 400
    future = (timezone.now() + timedelta(hours=2)).isoformat()
    assert create_order(client, menu_item, 1, order_type="PREORDER", scheduled_at=future).status_code == 201
    past = (timezone.now() - timedelta(hours=2)).isoformat()
    assert create_order(client, menu_item, 1, order_type="PREORDER", scheduled_at=past).status_code == 400


def test_dine_in_requires_table(client_for, customer, menu_item, table, other_restaurant):
    client = client_for(customer)
    assert create_order(client, menu_item, 1, order_type="DINE_IN").status_code == 400
    ok = create_order(client, menu_item, 1, order_type="DINE_IN", table=table.id)
    assert ok.status_code == 201
    assert ok.data["table"] == table.id


def test_full_order_workflow_reserves_and_deducts_stock(
    client_for, customer, waiter, cook, cashier, menu_item, ingredient, recipe, table
):
    customer_client = client_for(customer)
    order = create_order(customer_client, menu_item, 2, order_type="DINE_IN", table=table.id).data
    order_id = order["id"]

    # Accept: reserve 2 * 0.2 = 0.4 kg.
    accepted = client_for(waiter).post(f"/api/orders/{order_id}/transition/", {"action": "accept"}, format="json")
    assert accepted.status_code == 200, accepted.data
    assert accepted.data["status"] == "ACCEPTED"
    ingredient.refresh_from_db()
    table.refresh_from_db()
    assert ingredient.current_stock == Decimal("10")
    assert ingredient.reserved_stock == Decimal("0.4")
    assert ingredient.available_stock == Decimal("9.6")
    assert table.status == "OCCUPIED"
    assert StockReservation.objects.filter(order_id=order_id, status="ACTIVE").count() == 1

    # Prepare: deduct.
    prepared = client_for(cook).post(f"/api/orders/{order_id}/transition/", {"action": "prepare"}, format="json")
    assert prepared.status_code == 200, prepared.data
    ingredient.refresh_from_db()
    assert ingredient.current_stock == Decimal("9.6")
    assert ingredient.reserved_stock == Decimal("0")
    assert StockMovement.objects.filter(order_id=order_id, movement_type="ORDER_DEDUCT", quantity=Decimal("0.4")).count() == 1

    # Duplicate deduction is blocked by the status machine.
    again = client_for(cook).post(f"/api/orders/{order_id}/transition/", {"action": "prepare"}, format="json")
    assert again.status_code == 400
    assert StockMovement.objects.filter(order_id=order_id, movement_type="ORDER_DEDUCT").count() == 1

    assert client_for(cook).post(f"/api/orders/{order_id}/transition/", {"action": "ready"}, format="json").data["status"] == "READY"
    assert client_for(waiter).post(f"/api/orders/{order_id}/transition/", {"action": "serve"}, format="json").data["status"] == "SERVED"
    # Waiter cannot complete? Waiter is allowed. Cashier completes.
    completed = client_for(cashier).post(f"/api/orders/{order_id}/transition/", {"action": "complete"}, format="json")
    assert completed.status_code == 200
    assert completed.data["status"] == "COMPLETED"
    table.refresh_from_db()
    assert table.status == "FREE"
    assert completed.data["completed_at"] is not None
    assert OrderStatusHistory.objects.filter(order_id=order_id).count() == 6


def test_cancel_before_preparation_releases_reservation(client_for, customer, waiter, menu_item, ingredient, recipe):
    order = create_order(client_for(customer), menu_item, 3).data
    client_for(waiter).post(f"/api/orders/{order['id']}/transition/", {"action": "accept"}, format="json")
    ingredient.refresh_from_db()
    assert ingredient.reserved_stock == Decimal("0.6")

    cancelled = client_for(customer).post(
        f"/api/orders/{order['id']}/transition/", {"action": "cancel", "reason": "Changed my mind"}, format="json"
    )
    assert cancelled.status_code == 200, cancelled.data
    assert cancelled.data["status"] == "CANCELLED"
    assert cancelled.data["status_reason"] == "Changed my mind"
    ingredient.refresh_from_db()
    assert ingredient.reserved_stock == Decimal("0")
    assert ingredient.current_stock == Decimal("10")
    assert StockReservation.objects.filter(order_id=order["id"], status="RELEASED").count() == 1


def test_cannot_cancel_after_preparation_started(client_for, customer, waiter, cook, menu_item, ingredient, recipe):
    order = create_order(client_for(customer), menu_item, 1).data
    client_for(waiter).post(f"/api/orders/{order['id']}/transition/", {"action": "accept"}, format="json")
    client_for(cook).post(f"/api/orders/{order['id']}/transition/", {"action": "prepare"}, format="json")
    res = client_for(waiter).post(f"/api/orders/{order['id']}/transition/", {"action": "cancel"}, format="json")
    assert res.status_code == 400
    ingredient.refresh_from_db()
    assert ingredient.current_stock == Decimal("9.8")


def test_accept_fails_when_stock_is_insufficient(client_for, customer, waiter, menu_item, ingredient, recipe):
    ingredient.current_stock = Decimal("0.1")
    ingredient.save()
    order = create_order(client_for(customer), menu_item, 2).data
    res = client_for(waiter).post(f"/api/orders/{order['id']}/transition/", {"action": "accept"}, format="json")
    assert res.status_code == 400
    assert "Not enough stock" in res.data["detail"]
    order_obj = Order.objects.get(pk=order["id"])
    assert order_obj.status == "NEW"
    ingredient.refresh_from_db()
    assert ingredient.reserved_stock == 0


def test_reject_requires_reason_and_notifies_customer(client_for, customer, waiter, menu_item):
    order = create_order(client_for(customer), menu_item, 1).data
    no_reason = client_for(waiter).post(f"/api/orders/{order['id']}/transition/", {"action": "reject"}, format="json")
    assert no_reason.status_code == 400
    res = client_for(waiter).post(
        f"/api/orders/{order['id']}/transition/", {"action": "reject", "reason": "Out of ingredients"}, format="json"
    )
    assert res.status_code == 200
    assert res.data["status"] == "REJECTED"
    from apps.notifications.models import Notification

    assert Notification.objects.filter(user=customer, notification_type="ORDER_STATUS", data__order_id=order["id"]).exists()


def test_order_permissions(client_for, customer, waiter, cook, cashier, menu_item, ingredient, recipe):
    order = create_order(client_for(customer), menu_item, 1).data
    url = f"/api/orders/{order['id']}/transition/"
    # Customer cannot accept.
    assert client_for(customer).post(url, {"action": "accept"}, format="json").status_code == 403
    # Cook cannot accept.
    assert client_for(cook).post(url, {"action": "accept"}, format="json").status_code == 403
    # Cashier accepts, cook prepares.
    assert client_for(cashier).post(url, {"action": "accept"}, format="json").status_code == 200
    assert client_for(cashier).post(url, {"action": "prepare"}, format="json").status_code == 403
    assert client_for(cook).post(url, {"action": "prepare"}, format="json").status_code == 200
    assert client_for(cook).post(url, {"action": "ready"}, format="json").status_code == 200
    assert client_for(cook).post(url, {"action": "serve"}, format="json").status_code == 403
    assert client_for(waiter).post(url, {"action": "serve"}, format="json").status_code == 200


def test_customer_cannot_see_or_modify_other_customer_order(client_for, customer, other_customer, menu_item, waiter):
    order = create_order(client_for(customer), menu_item, 1).data
    other = client_for(other_customer)
    assert other.get(f"/api/orders/{order['id']}/").status_code == 404
    assert other.get("/api/orders/").data["count"] == 0
    assert other.post(f"/api/orders/{order['id']}/transition/", {"action": "cancel"}, format="json").status_code == 404
    assert other.post(f"/api/orders/{order['id']}/add-item/", {"menu_item": menu_item.id, "quantity": 1}, format="json").status_code == 404
    # Staff sees all restaurant orders.
    assert client_for(waiter).get("/api/orders/").data["count"] == 1


def test_cross_restaurant_isolation(client_for, owner, customer, other_owner, other_restaurant, menu_item, category, restaurant):
    order = create_order(client_for(customer), menu_item, 1).data
    other = client_for(other_owner)
    assert other.get("/api/orders/").data["count"] == 0
    assert other.get(f"/api/orders/{order['id']}/").status_code == 404
    assert other.post(f"/api/orders/{order['id']}/transition/", {"action": "accept"}, format="json").status_code == 404
    # Staff of another restaurant cannot order items from this restaurant's menu.
    res = create_order(other, menu_item, 1)
    assert res.status_code == 400
    # A customer cannot order an item that belongs to another restaurant either.
    from apps.menu.models import Category, MenuItem
    from apps.users.models import User

    foreign_category = Category.objects.create(restaurant=other_restaurant, name="Other")
    foreign_item = MenuItem.objects.create(restaurant=other_restaurant, category=foreign_category, name="X", price=1000)
    foreign_customer = User.objects.create_user(email="c3@test.uz", password="StrongPass123!", role="CUSTOMER", restaurant=restaurant)
    assert create_order(client_for(foreign_customer), foreign_item, 1).status_code == 400


def test_add_and_remove_items_adjust_reservations(client_for, customer, waiter, menu_item, ingredient, recipe):
    order = create_order(client_for(customer), menu_item, 2).data
    order_id = order["id"]
    waiter_client = client_for(waiter)
    waiter_client.post(f"/api/orders/{order_id}/transition/", {"action": "accept"}, format="json")
    ingredient.refresh_from_db()
    assert ingredient.reserved_stock == Decimal("0.4")

    # Change quantity to 5 -> 1.0 kg reserved.
    res = waiter_client.put(f"/api/orders/{order_id}/items/", {"items": [{"menu_item": menu_item.id, "quantity": 5}]}, format="json")
    assert res.status_code == 200, res.data
    assert Decimal(res.data["total_amount"]) == Decimal("150000.00")
    ingredient.refresh_from_db()
    assert ingredient.reserved_stock == Decimal("1.0")

    # Add another line.
    res = waiter_client.post(f"/api/orders/{order_id}/add-item/", {"menu_item": menu_item.id, "quantity": 1}, format="json")
    assert res.status_code == 200
    ingredient.refresh_from_db()
    assert ingredient.reserved_stock == Decimal("1.2")

    # Removing an item keeps at least one line.
    item_id = res.data["items"][0]["id"]
    res = waiter_client.delete(f"/api/orders/{order_id}/items/{item_id}/")
    assert res.status_code == 200
    res = waiter_client.delete(f"/api/orders/{order_id}/items/{res.data['items'][0]['id']}/")
    assert res.status_code == 400

    # Customer cannot edit items.
    assert client_for(customer).put(f"/api/orders/{order_id}/items/", {"items": [{"menu_item": menu_item.id, "quantity": 1}]}, format="json").status_code == 403


def test_items_cannot_be_edited_after_preparation_starts(client_for, customer, waiter, cook, menu_item, ingredient, recipe):
    order = create_order(client_for(customer), menu_item, 1).data
    client_for(waiter).post(f"/api/orders/{order['id']}/transition/", {"action": "accept"}, format="json")
    client_for(cook).post(f"/api/orders/{order['id']}/transition/", {"action": "prepare"}, format="json")
    res = client_for(waiter).put(f"/api/orders/{order['id']}/items/", {"items": [{"menu_item": menu_item.id, "quantity": 2}]}, format="json")
    assert res.status_code == 400


def test_staff_created_order_and_receipt(client_for, waiter, menu_item, table):
    client = client_for(waiter)
    res = create_order(
        client, menu_item, 2, order_type="DINE_IN", table=table.id, customer_name="Walk-in", waiter=None
    )
    assert res.status_code == 201, res.data
    order_id = res.data["id"]
    receipt = client.get(f"/api/orders/{order_id}/receipt/")
    assert receipt.status_code == 200
    assert Decimal(receipt.data["total_amount"]) == Decimal("60000.00")
    assert receipt.data["order"]["table"] == "1"
    assert receipt.data["restaurant"]["name"] == "Test Choyxona"
    assert len(receipt.data["items"]) == 1
