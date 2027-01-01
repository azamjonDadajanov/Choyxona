from decimal import Decimal

import pytest

from apps.orders import services as order_services
from apps.payments.models import Payment, Refund

pytestmark = pytest.mark.django_db


@pytest.fixture
def order(db, customer, menu_item, waiter):
    order, _ = order_services.create_order(
        restaurant=menu_item.restaurant,
        actor=customer,
        items=[{"menu_item": menu_item.id, "quantity": 2}],
        order_type="TAKEAWAY",
        customer=customer,
    )
    return order


def test_partial_and_full_payments(client_for, cashier, order):
    client = client_for(cashier)
    first = client.post("/api/payments/", {"order": order.id, "amount": "20000", "method": "CASH"}, format="json")
    assert first.status_code == 201, first.data
    order.refresh_from_db()
    assert order.paid_amount == Decimal("20000.00")
    assert order.payment_status == "PARTIAL"
    assert order.remaining_amount == Decimal("40000.00")

    second = client.post("/api/payments/", {"order": order.id, "amount": "40000", "method": "CARD"}, format="json")
    assert second.status_code == 201
    order.refresh_from_db()
    assert order.paid_amount == Decimal("60000.00")
    assert order.payment_status == "PAID"
    assert order.remaining_amount == Decimal("0.00")
    assert Payment.objects.filter(order=order).count() == 2


def test_overpayment_rejected(client_for, cashier, order):
    res = client_for(cashier).post("/api/payments/", {"order": order.id, "amount": "70000", "method": "CASH"}, format="json")
    assert res.status_code == 400
    order.refresh_from_db()
    assert order.paid_amount == 0


def test_payment_validation(client_for, cashier, order):
    client = client_for(cashier)
    assert client.post("/api/payments/", {"order": order.id, "amount": "0", "method": "CASH"}, format="json").status_code == 400
    assert client.post("/api/payments/", {"order": order.id, "amount": "1000", "method": "CRYPTO"}, format="json").status_code == 400
    assert client.post("/api/payments/", {"order": 999999, "amount": "1000", "method": "CASH"}, format="json").status_code == 400


def test_cancelled_order_payment_blocked(client_for, cashier, customer, order):
    order_services.transition_order(order.id, "cancel", customer)
    res = client_for(cashier).post("/api/payments/", {"order": order.id, "amount": "1000", "method": "CASH"}, format="json")
    assert res.status_code == 400


def test_refund_flow(client_for, cashier, customer, owner, order):
    cashier_client = client_for(cashier)
    payment = cashier_client.post("/api/payments/", {"order": order.id, "amount": "60000", "method": "CARD"}, format="json").data
    order.refresh_from_db()
    assert order.payment_status == "PAID"

    refund = cashier_client.post(
        "/api/refunds/", {"payment": payment["id"], "amount": "10000", "reason": "Cold dish"}, format="json"
    )
    assert refund.status_code == 201, refund.data
    order.refresh_from_db()
    assert order.paid_amount == Decimal("50000.00")
    assert order.payment_status == "PARTIAL"
    assert Refund.objects.filter(order=order).count() == 1

    # Cannot refund more than the refundable amount.
    too_much = cashier_client.post(
        "/api/refunds/", {"payment": payment["id"], "amount": "60000", "reason": "Too much"}, format="json"
    )
    assert too_much.status_code == 400
    # Reason is required.
    assert cashier_client.post(
        "/api/refunds/", {"payment": payment["id"], "amount": "100", "reason": ""}, format="json"
    ).status_code == 400
    # Payment history shows refunds.
    payments = cashier_client.get(f"/api/payments/?order={order.id}")
    assert Decimal(payments.data["results"][0]["refunded_amount"]) == Decimal("10000.00")


def test_payment_permissions_and_isolation(client_for, waiter, customer, cashier, owner, order, other_owner):
    assert client_for(waiter).get("/api/payments/").status_code == 403
    assert client_for(customer).get("/api/payments/").status_code == 403
    assert client_for(customer).post("/api/payments/", {"order": order.id, "amount": "1000", "method": "CASH"}, format="json").status_code == 403
    # Staff of another restaurant cannot pay this order or see it.
    other = client_for(other_owner)
    assert other.get("/api/payments/").data["count"] == 0
    assert other.post("/api/payments/", {"order": order.id, "amount": "1000", "method": "CASH"}, format="json").status_code == 400


def test_receipt_includes_payments(client_for, cashier, waiter, order):
    client_for(cashier).post("/api/payments/", {"order": order.id, "amount": "30000", "method": "CASH"}, format="json")
    res = client_for(waiter).get(f"/api/orders/{order.id}/receipt/")
    assert res.status_code == 200
    assert Decimal(str(res.data["paid_amount"])) == Decimal("30000.00")
    assert Decimal(str(res.data["remaining_amount"])) == Decimal("30000.00")
    assert len(res.data["payments"]) == 1
    assert res.data["payment_status"] == "PARTIAL"
