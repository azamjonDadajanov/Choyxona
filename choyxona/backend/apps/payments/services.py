from decimal import Decimal

from django.db import transaction

from apps.notifications.models import Notification
from apps.notifications.services import create_notification
from apps.orders.models import Order
from core.audit import log_action
from core.exceptions import BusinessError

from .models import Payment, Refund

ZERO = Decimal("0")


def _to_amount(value):
    try:
        amount = Decimal(str(value))
    except Exception:
        raise BusinessError("Amount must be a valid number.")
    if amount <= ZERO:
        raise BusinessError("Amount must be greater than zero.")
    return amount.quantize(Decimal("0.01"))


@transaction.atomic
def add_payment(order_id, amount, method, actor, note=""):
    try:
        order = Order.objects.select_for_update().select_related("restaurant", "customer").get(pk=order_id)
    except Order.DoesNotExist:
        raise BusinessError("Order not found.")
    if order.status in (Order.Status.CANCELLED, Order.Status.REJECTED):
        raise BusinessError("Cannot take payment for a cancelled or rejected order.")
    if method not in dict(Payment.Method.choices):
        raise BusinessError("Payment method must be CASH or CARD.")
    amount = _to_amount(amount)
    remaining = order.total_amount - order.paid_amount
    if remaining <= ZERO:
        raise BusinessError("This order is already fully paid.")
    if amount > remaining:
        raise BusinessError(f"Amount exceeds the remaining balance of {remaining} {order.restaurant.currency}.")

    payment = Payment.objects.create(
        restaurant=order.restaurant,
        order=order,
        amount=amount,
        method=method,
        note=(note or "").strip()[:255],
        created_by=actor if getattr(actor, "is_authenticated", False) else None,
    )
    order.paid_amount = order.paid_amount + amount
    order.save(update_fields=["paid_amount", "updated_at"])

    if order.customer_id:
        fully = order.paid_amount >= order.total_amount
        create_notification(
            order.customer,
            Notification.Type.PAYMENT,
            f"Payment received for order #{order.id}",
            f"Paid {amount} {order.restaurant.currency}. "
            + ("The order is fully paid." if fully else f"Remaining: {order.remaining_amount} {order.restaurant.currency}."),
            data={"order_id": order.id, "amount": str(amount), "paid": str(order.paid_amount)},
            restaurant=order.restaurant,
        )
    log_action(actor, "payment_created", payment, details={"order": order.id, "amount": str(amount), "method": method})
    return payment


@transaction.atomic
def refund_payment(payment_id, amount, reason, actor):
    try:
        payment = (
            Payment.objects.select_for_update()
            .select_related("order", "order__restaurant", "order__customer")
            .get(pk=payment_id)
        )
    except Payment.DoesNotExist:
        raise BusinessError("Payment not found.")
    reason = (reason or "").strip()
    if not reason:
        raise BusinessError("A reason is required for a refund.")
    amount = _to_amount(amount)
    refunded = sum((r.amount for r in payment.refunds.all()), start=ZERO)
    refundable = payment.amount - refunded
    if amount > refundable:
        raise BusinessError(f"Refund exceeds the refundable amount of {refundable}.")

    order = Order.objects.select_for_update().get(pk=payment.order_id)
    refund = Refund.objects.create(
        restaurant=payment.restaurant,
        payment=payment,
        order=order,
        amount=amount,
        reason=reason[:255],
        created_by=actor if getattr(actor, "is_authenticated", False) else None,
    )
    order.paid_amount = max(ZERO, order.paid_amount - amount)
    order.save(update_fields=["paid_amount", "updated_at"])
    if order.customer_id:
        create_notification(
            order.customer,
            Notification.Type.PAYMENT,
            f"Refund issued for order #{order.id}",
            f"Refunded {amount} {order.restaurant.currency}. Reason: {reason}",
            data={"order_id": order.id, "amount": str(amount), "refund_id": refund.id},
            restaurant=order.restaurant,
        )
    log_action(actor, "refund_created", refund, details={"order": order.id, "amount": str(amount), "reason": reason})
    return refund
