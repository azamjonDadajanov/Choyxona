from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.expenses.models import Expense, ExpenseCategory
from apps.orders import services as order_services
from apps.payments.services import add_payment
from apps.reviews.models import Review
from apps.warehouse.services import receive_stock

pytestmark = pytest.mark.django_db


@pytest.fixture
def staff_actor(db, restaurant, waiter, cook, cashier, owner):
    return owner


def make_completed(restaurant, customer, menu_item, owner, waiter, cook, cashier):
    order, _ = order_services.create_order(
        restaurant=restaurant,
        actor=customer,
        items=[{"menu_item": menu_item.id, "quantity": 2}],
        order_type="TAKEAWAY",
        customer=customer,
    )
    order_services.transition_order(order.id, "accept", waiter)
    order_services.transition_order(order.id, "prepare", cook)
    order_services.transition_order(order.id, "ready", cook)
    order_services.transition_order(order.id, "serve", waiter)
    order_services.transition_order(order.id, "complete", cashier)
    order.refresh_from_db()
    return order


def test_customer_can_review_completed_order_item(client_for, customer, menu_item, owner, waiter, cook, cashier, restaurant):
    order = make_completed(restaurant, customer, menu_item, owner, waiter, cook, cashier)
    client = client_for(customer)
    res = client.post(
        "/api/reviews/",
        {"order": order.id, "menu_item": menu_item.id, "rating": 5, "comment": "Delicious!"},
        format="json",
    )
    assert res.status_code == 201, res.data
    menu_item.refresh_from_db()
    assert menu_item.rating_avg == Decimal("5.00")
    assert menu_item.rating_count == 1

    # Duplicate review is rejected.
    dup = client.post("/api/reviews/", {"order": order.id, "menu_item": menu_item.id, "rating": 4}, format="json")
    assert dup.status_code == 400

    # Public listing shows the review and rating.
    public = client_for(cashier).get(f"/api/reviews/?menu_item={menu_item.id}&public=true")
    assert public.status_code == 200
    assert public.data["count"] == 1
    item = client_for(cashier).get(f"/api/menu/items/{menu_item.id}/")
    assert item.data["rating_avg"] == "5.00"


def test_cannot_review_incomplete_or_foreign_order(client_for, customer, other_customer, menu_item, owner, waiter, cook, cashier, restaurant):
    pending, _ = order_services.create_order(
        restaurant=restaurant, actor=customer, items=[{"menu_item": menu_item.id, "quantity": 1}], customer=customer
    )
    res = client_for(customer).post("/api/reviews/", {"order": pending.id, "rating": 5}, format="json")
    assert res.status_code == 400

    order = make_completed(restaurant, customer, menu_item, owner, waiter, cook, cashier)
    foreign = client_for(other_customer).post("/api/reviews/", {"order": order.id, "rating": 5}, format="json")
    assert foreign.status_code == 400
    # Rating range validation.
    assert client_for(customer).post("/api/reviews/", {"order": order.id, "rating": 6}, format="json").status_code == 400


def test_restaurant_review_and_admin_reply_and_moderation(client_for, customer, menu_item, owner, waiter, cook, cashier, restaurant):
    order = make_completed(restaurant, customer, menu_item, owner, waiter, cook, cashier)
    res = client_for(customer).post(
        "/api/reviews/", {"order": order.id, "rating": 4, "comment": "Nice place"}, format="json"
    )
    assert res.status_code == 201, res.data
    review_id = res.data["id"]

    # Customer cannot reply or moderate.
    assert client_for(customer).post(f"/api/reviews/{review_id}/reply/", {"reply": "Hi"}, format="json").status_code == 403
    assert client_for(owner).post(f"/api/reviews/{review_id}/reply/", {"reply": "Thank you!"}, format="json").status_code == 200

    # Another restaurant's owner cannot moderate.
    from apps.users.models import User

    other = User.objects.create_user(email="o2@test.uz", password="StrongPass123!", role="OWNER")
    from apps.restaurants.models import Restaurant

    other.restaurant = Restaurant.objects.create(name="Second")
    other.save()
    assert client_for(other).post(f"/api/reviews/{review_id}/moderate/", {"status": "REJECTED"}, format="json").status_code == 404


def test_item_rating_recalculated_after_moderation(client_for, customer, menu_item, owner, waiter, cook, cashier, restaurant):
    order = make_completed(restaurant, customer, menu_item, owner, waiter, cook, cashier)
    review = client_for(customer).post(
        "/api/reviews/", {"order": order.id, "menu_item": menu_item.id, "rating": 3}, format="json"
    ).data
    menu_item.refresh_from_db()
    assert menu_item.rating_avg == Decimal("3.00")

    rejected = client_for(owner).post(f"/api/reviews/{review['id']}/moderate/", {"status": "REJECTED"}, format="json")
    assert rejected.status_code == 200
    menu_item.refresh_from_db()
    assert menu_item.rating_avg == Decimal("0.00")
    assert menu_item.rating_count == 0


def test_reports_summary_and_export(client_for, owner, customer, menu_item, waiter, cook, cashier, restaurant):
    order = make_completed(restaurant, customer, menu_item, owner, waiter, cook, cashier)
    add_payment(order.id, order.total_amount, "CASH", cashier)
    category = ExpenseCategory.objects.create(restaurant=restaurant, name="Rent")
    Expense.objects.create(restaurant=restaurant, category=category, amount=Decimal("10000"), date=timezone.localdate(), created_by=owner)

    client = client_for(owner)
    res = client.get("/api/reports/summary/?period=daily")
    assert res.status_code == 200, res.data
    assert Decimal(res.data["revenue"]["net"]) == Decimal("60000.00")
    assert Decimal(res.data["expenses"]["total"]) == Decimal("10000.00")
    assert Decimal(res.data["estimated_profit"]) == Decimal("50000.00")
    assert res.data["orders"]["completed"] == 1
    assert res.data["top_items"][0]["name"] == "Osh (Plov)"
    assert len(res.data["revenue_series"]) == 1

    export = client.get("/api/reports/export/?report=summary&period=daily")
    assert export.status_code == 200
    assert export["Content-Type"] == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert export.content[:2] == b"PK"

    weekly = client.get("/api/reports/summary/?period=weekly")
    assert weekly.status_code == 200
    monthly = client.get("/api/reports/summary/?period=monthly")
    assert monthly.status_code == 200
    bad = client.get("/api/reports/summary/?date_from=2026-05-05&date_to=2026-05-01")
    assert bad.status_code == 400


def test_dashboard_and_report_permissions(client_for, owner, waiter, customer, cashier, restaurant):
    assert client_for(owner).get("/api/reports/dashboard/").status_code == 200
    assert client_for(waiter).get("/api/reports/dashboard/").status_code == 200
    assert client_for(cashier).get("/api/reports/summary/").status_code == 200
    assert client_for(waiter).get("/api/reports/summary/").status_code == 403
    assert client_for(customer).get("/api/reports/dashboard/").status_code == 403
    assert client_for(waiter).get("/api/reports/export/").status_code == 403


def test_dashboard_data(client_for, owner, customer, menu_item, waiter, cook, cashier, restaurant):
    order = make_completed(restaurant, customer, menu_item, owner, waiter, cook, cashier)
    add_payment(order.id, order.total_amount, "CARD", cashier)
    res = client_for(owner).get("/api/reports/dashboard/")
    assert res.status_code == 200, res.data
    assert Decimal(res.data["today"]["revenue"]["net"]) == Decimal("60000.00")
    assert len(res.data["revenue_series"]) == 7
    assert res.data["recent_orders"][0]["id"] == order.id


def test_audit_log_records_staff_actions(client_for, owner, waiter, customer, menu_item, restaurant):
    order, _ = order_services.create_order(
        restaurant=restaurant, actor=customer, items=[{"menu_item": menu_item.id, "quantity": 1}], customer=customer
    )
    client_for(waiter).post(f"/api/orders/{order.id}/transition/", {"action": "accept"}, format="json")
    logs = client_for(owner).get("/api/audit-logs/")
    assert logs.status_code == 200
    actions = [entry["action"] for entry in logs.data["results"]]
    assert "order_created" in actions
    assert "order_accept" in actions
    assert client_for(waiter).get("/api/audit-logs/").status_code == 403


def test_low_stock_export_includes_stock_consumption(client_for, owner, customer, menu_item, ingredient, recipe, waiter, cook, cashier, restaurant):
    order = make_completed(restaurant, customer, menu_item, owner, waiter, cook, cashier)
    res = client_for(owner).get("/api/reports/summary/?period=daily")
    assert res.status_code == 200
    consumption = res.data["stock_consumption"]
    assert any(row["ingredient"] == "Rice" and Decimal(row["quantity"]) == Decimal("0.4") for row in consumption)
