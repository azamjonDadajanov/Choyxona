"""Order lifecycle: creation, item editing, status transitions and stock side effects."""
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from apps.menu.models import MenuItem
from apps.notifications.models import Notification
from apps.notifications.services import (
    create_notification,
    notify_roles,
    order_admin_markup,
)
from apps.recipes.services import deduct_order_stock, release_order_stock, reserve_order_stock
from apps.tables.models import Table
from apps.users.models import User
from rest_framework.exceptions import PermissionDenied

from core.audit import log_action
from core.exceptions import BusinessError

from .models import Order, OrderItem, OrderStatusHistory

ZERO = Decimal("0")
MAX_ITEM_QUANTITY = 50

ACTION_MAP = {
    "accept": (("NEW",), Order.Status.ACCEPTED),
    "reject": (("NEW",), Order.Status.REJECTED),
    "prepare": (("ACCEPTED",), Order.Status.PREPARING),
    "ready": (("PREPARING",), Order.Status.READY),
    "serve": (("READY",), Order.Status.SERVED),
    "complete": (("SERVED",), Order.Status.COMPLETED),
    "cancel": (("NEW", "ACCEPTED"), Order.Status.CANCELLED),
}

ACTION_ROLES = {
    "accept": {User.Role.OWNER, User.Role.MANAGER, User.Role.WAITER, User.Role.CASHIER},
    "reject": {User.Role.OWNER, User.Role.MANAGER, User.Role.WAITER, User.Role.CASHIER},
    "prepare": {User.Role.OWNER, User.Role.MANAGER, User.Role.COOK, User.Role.WAITER},
    "ready": {User.Role.OWNER, User.Role.MANAGER, User.Role.COOK, User.Role.WAITER},
    "serve": {User.Role.OWNER, User.Role.MANAGER, User.Role.WAITER},
    "complete": {User.Role.OWNER, User.Role.MANAGER, User.Role.WAITER, User.Role.CASHIER},
    "cancel": {User.Role.OWNER, User.Role.MANAGER, User.Role.WAITER, User.Role.CASHIER},
}

ORDER_NOTIFY_ROLES = (User.Role.OWNER, User.Role.MANAGER, User.Role.WAITER, User.Role.CASHIER)


def is_restaurant_staff(user, restaurant_id):
    if not getattr(user, "is_authenticated", False):
        return False
    if user.is_superuser or user.role == User.Role.SUPER_ADMIN:
        return True
    return user.role in User.STAFF_ROLES and user.restaurant_id == restaurant_id


def _normalize_items(items):
    """Validate incoming item payloads and return [(menu_item_id, quantity, comment)]."""
    if not items:
        raise BusinessError("The order must contain at least one item.")
    normalized = []
    for raw in items:
        menu_item_id = raw.get("menu_item") or raw.get("menu_item_id")
        try:
            quantity = int(raw.get("quantity", 0))
        except (TypeError, ValueError):
            raise BusinessError("Item quantity must be a number.")
        if not menu_item_id:
            raise BusinessError("Each order item needs a menu item.")
        if quantity < 1 or quantity > MAX_ITEM_QUANTITY:
            raise BusinessError(f"Item quantity must be between 1 and {MAX_ITEM_QUANTITY}.")
        comment = (raw.get("comment") or "").strip()[:255]
        normalized.append((int(menu_item_id), quantity, comment))
    return normalized


def _build_order_items(restaurant, normalized_items):
    """Load menu items from DB and compute prices on the server."""
    ids = {menu_item_id for menu_item_id, _q, _c in normalized_items}
    menu_items = {
        item.id: item
        for item in MenuItem.objects.select_related("category").filter(id__in=ids, restaurant=restaurant)
    }
    if len(menu_items) != len(ids):
        raise BusinessError("One or more menu items were not found in this restaurant.")
    built = []
    for menu_item_id, quantity, comment in normalized_items:
        menu_item = menu_items[menu_item_id]
        if not menu_item.is_available or not menu_item.category.is_active:
            raise BusinessError(f"'{menu_item.name}' is not available right now.")
        built.append(
            {
                "menu_item": menu_item,
                "name": menu_item.name,
                "unit_price": menu_item.price,
                "quantity": quantity,
                "comment": comment,
                "line_total": (menu_item.price * quantity).quantize(Decimal("0.01")),
            }
        )
    return built


def _recalculate_totals(order, built_items):
    subtotal = sum((row["line_total"] for row in built_items), start=ZERO)
    fee_percent = order.restaurant.service_fee_percent or ZERO
    service_fee = (subtotal * fee_percent / Decimal("100")).quantize(Decimal("0.01"))
    total = subtotal + service_fee
    if order.paid_amount > total:
        raise BusinessError("New total is lower than the amount already paid. Issue a refund first.")
    order.subtotal = subtotal
    order.service_fee = service_fee
    order.total_amount = total


def _validate_table(order, table):
    if table is None:
        return
    if table.restaurant_id != order.restaurant_id:
        raise BusinessError("Table belongs to another restaurant.")
    if not table.is_active or table.status == Table.Status.INACTIVE:
        raise BusinessError("This table is not available.")


def _free_table_if_unused(table, exclude_order_id=None):
    if table is None:
        return
    qs = Order.objects.filter(
        table=table,
        status__in=[Order.Status.ACCEPTED, Order.Status.PREPARING, Order.Status.READY, Order.Status.SERVED],
    )
    if exclude_order_id:
        qs = qs.exclude(pk=exclude_order_id)
    if not qs.exists() and table.status == Table.Status.OCCUPIED:
        table.status = Table.Status.FREE
        table.save(update_fields=["status", "updated_at"])


def _notify_customer(order, title, message, extra=None):
    if order.customer_id:
        create_notification(
            order.customer,
            Notification.Type.ORDER_STATUS,
            title,
            message,
            data={"order_id": order.id, "status": order.status, **(extra or {})},
            restaurant=order.restaurant,
        )


def _notify_staff_new_order(order):
    notify_roles(
        order.restaurant,
        ORDER_NOTIFY_ROLES,
        Notification.Type.NEW_ORDER,
        f"New order #{order.id}",
        f"{order.get_order_type_display()} order, total {order.total_amount} {order.restaurant.currency}.",
        data={"order_id": order.id},
        markup_factory=lambda user: order_admin_markup(order.id),
    )


@transaction.atomic
def create_order(restaurant, actor, items, order_type=Order.Type.TAKEAWAY, table=None, waiter=None,
                 customer=None, customer_name="", customer_phone="", comment="", scheduled_at=None,
                 idempotency_key="", is_staff_order=False):
    if order_type not in dict(Order.Type.choices):
        raise BusinessError("Invalid order type.")
    if idempotency_key:
        existing = Order.objects.filter(restaurant=restaurant, idempotency_key=idempotency_key).first()
        if existing:
            return existing, False

    normalized = _normalize_items(items)
    now = timezone.now()

    if order_type == Order.Type.DINE_IN and table is None:
        raise BusinessError("A table is required for dine-in orders.")
    if table is not None and table.restaurant_id != restaurant.id:
        raise BusinessError("Table belongs to another restaurant.")
    if order_type == Order.Type.TAKEAWAY:
        table = None
    if order_type == Order.Type.PREORDER:
        if scheduled_at is None:
            raise BusinessError("Preorder requires a scheduled time.")
        if scheduled_at <= now:
            raise BusinessError("Preorder time must be in the future.")

    if waiter is not None and (not waiter.is_staff_role and not waiter.is_superuser):
        raise BusinessError("Assigned waiter must be a staff member.")
    if waiter is not None and waiter.restaurant_id not in (None, restaurant.id):
        raise BusinessError("Assigned waiter belongs to another restaurant.")
    if table is not None:
        table = Table.objects.select_for_update().get(pk=table.pk)
        if not table.is_active or table.status in (Table.Status.INACTIVE, Table.Status.OCCUPIED):
            raise BusinessError(f"Table {table.number} is not available.")

    built = _build_order_items(restaurant, normalized)
    order = Order(
        restaurant=restaurant,
        customer=customer,
        created_by=actor if getattr(actor, "is_authenticated", False) else None,
        order_type=order_type,
        table=table,
        waiter=waiter,
        customer_name=(customer_name or (customer.full_name if customer else "")).strip()[:150],
        customer_phone=(customer_phone or (getattr(customer, "phone", "") if customer else "")).strip()[:32],
        comment=(comment or "").strip()[:500],
        scheduled_at=scheduled_at if order_type == Order.Type.PREORDER else None,
        idempotency_key=idempotency_key or "",
    )
    _recalculate_totals(order, built)

    try:
        with transaction.atomic():
            order.save()
    except IntegrityError:
        existing = Order.objects.filter(restaurant=restaurant, idempotency_key=idempotency_key).first()
        if existing:
            return existing, False
        raise

    OrderItem.objects.bulk_create(
        [OrderItem(order=order, comment=row["comment"], **{k: v for k, v in row.items() if k != "comment"}) for row in built]
    )
    OrderStatusHistory.objects.create(
        order=order, from_status="", to_status=Order.Status.NEW, changed_by=order.created_by,
        note="Order created" + (" by staff" if is_staff_order else ""),
    )
    order.refresh_from_db()

    if not is_staff_order:
        _notify_staff_new_order(order)
        _notify_customer(
            order,
            f"Order #{order.id} received",
            "Thank you! We received your order and will accept it soon.",
        )
    log_action(actor, "order_created", order, details={"total": str(order.total_amount), "type": order_type})
    return order, True


@transaction.atomic
def set_order_items(order_id, items, actor):
    order = (
        Order.objects.select_for_update()
        .select_related("restaurant", "table")
        .prefetch_related("items")
        .get(pk=order_id)
    )
    if order.status not in (Order.Status.NEW, Order.Status.ACCEPTED):
        raise BusinessError("Items can be changed only before preparation starts.")
    normalized = _normalize_items(items)
    built = _build_order_items(order.restaurant, normalized)

    if order.status == Order.Status.ACCEPTED:
        release_order_stock(order, actor)
    order.items.all().delete()
    OrderItem.objects.bulk_create(
        [OrderItem(order=order, comment=row["comment"], **{k: v for k, v in row.items() if k != "comment"}) for row in built]
    )
    _recalculate_totals(order, built)
    order.save(update_fields=["subtotal", "service_fee", "total_amount", "updated_at"])
    if order.status == Order.Status.ACCEPTED:
        reserve_order_stock(order)
    log_action(actor, "order_items_updated", order, details={"items": len(built), "total": str(order.total_amount)})
    return order


@transaction.atomic
def add_order_item(order_id, item, actor):
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status not in (Order.Status.NEW, Order.Status.ACCEPTED):
        raise BusinessError("Items can be changed only before preparation starts.")
    existing = [
        {"menu_item": i.menu_item_id, "quantity": i.quantity, "comment": i.comment}
        for i in order.items.all()
        if i.menu_item_id
    ]
    existing.append(item)
    return set_order_items(order_id, existing, actor)


@transaction.atomic
def remove_order_item(order_id, item_id, actor):
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status not in (Order.Status.NEW, Order.Status.ACCEPTED):
        raise BusinessError("Items can be changed only before preparation starts.")
    items = list(order.items.all())
    if not any(i.id == item_id for i in items):
        raise BusinessError("Order item not found.")
    remaining = [
        {"menu_item": i.menu_item_id, "quantity": i.quantity, "comment": i.comment}
        for i in items
        if i.id != item_id and i.menu_item_id
    ]
    if not remaining:
        raise BusinessError("An order must keep at least one item. Cancel the order instead.")
    return set_order_items(order_id, remaining, actor)


def get_available_actions(order, user):
    if not user or not user.is_authenticated:
        return []
    actions = []
    staff = is_restaurant_staff(user, order.restaurant_id)
    superuser = user.is_superuser or user.role == User.Role.SUPER_ADMIN
    for action, (from_statuses, _next) in ACTION_MAP.items():
        if order.status not in from_statuses:
            continue
        if staff:
            if superuser or user.role in ACTION_ROLES[action]:
                actions.append(action)
        elif action == "cancel" and order.customer_id == user.id:
            actions.append("cancel")
    return actions


@transaction.atomic
def transition_order(order_id, action, actor, reason=""):
    try:
        order = (
            Order.objects.select_for_update()
            .select_related("restaurant", "table", "customer", "waiter")
            .get(pk=order_id)
        )
    except Order.DoesNotExist:
        raise BusinessError("Order not found.")
    if action not in ACTION_MAP:
        raise BusinessError("Unknown order action.")
    from_statuses, new_status = ACTION_MAP[action]
    if order.status not in from_statuses:
        raise BusinessError(f"Order #{order.id} cannot be moved from {order.status} with action '{action}'.")

    staff = is_restaurant_staff(actor, order.restaurant_id)
    superuser = actor.is_superuser or actor.role == User.Role.SUPER_ADMIN
    if staff:
        if not superuser and actor.role not in ACTION_ROLES[action]:
            raise PermissionDenied("You do not have permission for this order action.")
    else:
        if action != "cancel" or order.customer_id != actor.id:
            raise PermissionDenied("You do not have permission for this order action.")

    reason = (reason or "").strip()
    if action == "reject" and not reason:
        raise BusinessError("A reason is required to reject an order.")
    if action in ("cancel", "reject") and not reason:
        reason = "Cancelled by customer" if not staff else "Cancelled by staff"
    if len(reason) > 255:
        reason = reason[:255]

    now = timezone.now()
    old_status = order.status
    note = reason

    if action == "accept":
        if order.order_type == Order.Type.DINE_IN and order.table is not None:
            table = Table.objects.select_for_update().get(pk=order.table_id)
            if not table.is_active or table.status == Table.Status.INACTIVE:
                raise BusinessError("The assigned table is not active.")
            if table.status == Table.Status.OCCUPIED:
                raise BusinessError(f"Table {table.number} is occupied by another order.")
            table.status = Table.Status.OCCUPIED
            table.save(update_fields=["status", "updated_at"])
        reserve_order_stock(order)
        order.accepted_at = now
        if order.waiter_id is None and actor.role == User.Role.WAITER:
            order.waiter = actor
    elif action == "prepare":
        deduct_order_stock(order, actor)
    elif action in ("cancel", "reject"):
        release_order_stock(order, actor)
        if order.table_id:
            _free_table_if_unused(order.table, exclude_order_id=order.id)
    elif action == "complete":
        order.completed_at = now
        if order.table_id:
            _free_table_if_unused(order.table, exclude_order_id=order.id)

    order.status = new_status
    if reason and action in ("cancel", "reject"):
        order.status_reason = reason
    order.save()
    OrderStatusHistory.objects.create(
        order=order, from_status=old_status, to_status=new_status, changed_by=actor, note=note
    )

    title = f"Order #{order.id}: {new_status.lower()}"
    message = f"Your order status changed to {order.get_status_display()}."
    if reason and new_status in (Order.Status.CANCELLED, Order.Status.REJECTED):
        message += f" Reason: {reason}"
    _notify_customer(order, title, message)
    log_action(actor, f"order_{action}", order, details={"from": old_status, "to": new_status, "reason": reason})
    return order


def build_receipt(order):
    from apps.payments.models import Payment, Refund

    payments = Payment.objects.filter(order=order).select_related("created_by").order_by("created_at")
    refunds = Refund.objects.filter(order=order).select_related("created_by").order_by("created_at")
    return {
        "restaurant": {
            "name": order.restaurant.name,
            "address": order.restaurant.address,
            "phone": order.restaurant.phone,
            "currency": order.restaurant.currency,
        },
        "order": {
            "id": order.id,
            "order_type": order.order_type,
            "order_type_display": order.get_order_type_display(),
            "status": order.status,
            "status_display": order.get_status_display(),
            "table": order.table.number if order.table_id else None,
            "waiter": order.waiter.full_name if order.waiter_id else None,
            "customer_name": order.customer_name,
            "customer_phone": order.customer_phone,
            "created_at": order.created_at,
            "completed_at": order.completed_at,
        },
        "items": [
            {
                "name": item.name,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "line_total": item.line_total,
                "comment": item.comment,
            }
            for item in order.items.all()
        ],
        "subtotal": order.subtotal,
        "service_fee": order.service_fee,
        "total_amount": order.total_amount,
        "paid_amount": order.paid_amount,
        "remaining_amount": order.remaining_amount,
        "payment_status": order.payment_status,
        "payments": [
            {
                "id": p.id,
                "amount": p.amount,
                "method": p.method,
                "method_display": p.get_method_display(),
                "created_at": p.created_at,
                "cashier": p.created_by.full_name if p.created_by_id else None,
            }
            for p in payments
        ],
        "refunds": [
            {
                "id": r.id,
                "amount": r.amount,
                "reason": r.reason,
                "created_at": r.created_at,
                "cashier": r.created_by.full_name if r.created_by_id else None,
            }
            for r in refunds
        ],
    }
