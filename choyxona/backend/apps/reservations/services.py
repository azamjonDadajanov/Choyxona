from django.db import transaction
from django.utils import timezone

from apps.notifications.models import Notification
from apps.notifications.services import (
    create_notification,
    notify_roles,
    reservation_admin_markup,
)
from apps.tables.models import Table
from rest_framework.exceptions import PermissionDenied

from core.audit import log_action
from core.exceptions import BusinessError

from .models import Reservation

STAFF_ROLES = ("OWNER", "MANAGER", "WAITER", "CASHIER")

TRANSITIONS = {
    "confirm": (Reservation.Status.PENDING, Reservation.Status.CONFIRMED),
    "reject": (Reservation.Status.PENDING, Reservation.Status.REJECTED),
    "cancel": ((Reservation.Status.PENDING, Reservation.Status.CONFIRMED), Reservation.Status.CANCELLED),
    "complete": (Reservation.Status.CONFIRMED, Reservation.Status.COMPLETED),
    "no_show": (Reservation.Status.CONFIRMED, Reservation.Status.NO_SHOW),
}


def _notify_customer(reservation, title, message):
    if reservation.user_id:
        create_notification(
            reservation.user,
            Notification.Type.RESERVATION_STATUS,
            title,
            message,
            data={"reservation_id": reservation.id, "status": reservation.status},
            restaurant=reservation.restaurant,
        )


@transaction.atomic
def create_reservation(restaurant, *, table, customer_name, customer_phone, guests, date, start_time, end_time,
                       note="", actor=None, is_staff=False, user=None):
    if start_time >= end_time:
        raise BusinessError("End time must be after start time.")
    if not restaurant.is_within_working_hours(start_time, end_time):
        raise BusinessError(
            f"Reservation must be within working hours "
            f"({restaurant.working_hours_open:%H:%M} - {restaurant.working_hours_close:%H:%M})."
        )
    if restaurant.working_days and date.weekday() not in restaurant.working_days:
        raise BusinessError("The restaurant is closed on this weekday.")

    now = timezone.localtime()
    if date < now.date():
        raise BusinessError("Reservation date cannot be in the past.")
    if date == now.date() and start_time <= now.time():
        raise BusinessError("Reservation time must be in the future.")

    # Lock the table row so two overlapping reservations cannot be created at the same time.
    try:
        table = Table.objects.select_for_update().get(pk=table.pk)
    except Table.DoesNotExist:
        raise BusinessError("Table not found.")
    if table.restaurant_id != restaurant.id:
        raise BusinessError("Table belongs to another restaurant.")
    if not table.is_active or table.status == Table.Status.INACTIVE:
        raise BusinessError("This table is not available for reservations.")
    if guests > table.capacity:
        raise BusinessError(f"Table {table.number} seats only {table.capacity} guests.")

    overlap = Reservation.objects.filter(
        restaurant=restaurant,
        table=table,
        date=date,
        status__in=Reservation.ACTIVE_STATUSES,
        start_time__lt=end_time,
        end_time__gt=start_time,
    ).exists()
    if overlap:
        raise BusinessError("This table is already reserved for the selected time.")

    reservation = Reservation.objects.create(
        restaurant=restaurant,
        user=user,
        created_by=actor if getattr(actor, "is_authenticated", False) else None,
        table=table,
        customer_name=customer_name.strip(),
        customer_phone=customer_phone.strip(),
        guests=guests,
        date=date,
        start_time=start_time,
        end_time=end_time,
        note=note,
        status=Reservation.Status.CONFIRMED if is_staff else Reservation.Status.PENDING,
    )
    if not is_staff:
        notify_roles(
            restaurant,
            STAFF_ROLES,
            Notification.Type.NEW_RESERVATION,
            f"New reservation request #{reservation.id}",
            f"{reservation.customer_name}, {reservation.guests} guests, {reservation.date} "
            f"{reservation.start_time:%H:%M}-{reservation.end_time:%H:%M}, table {table.number}.",
            data={"reservation_id": reservation.id},
            markup_factory=lambda user: reservation_admin_markup(reservation.id),
        )
        _notify_customer(reservation, "Reservation received", "We received your reservation request.")
    log_action(actor, "reservation_created", reservation, details={"status": reservation.status})
    return reservation


@transaction.atomic
def transition_reservation(reservation_id, action, actor, reason=""):
    try:
        reservation = (
            Reservation.objects.select_for_update()
            .select_related("table", "restaurant", "user")
            .get(pk=reservation_id)
        )
    except Reservation.DoesNotExist:
        raise BusinessError("Reservation not found.")
    if action not in TRANSITIONS:
        raise BusinessError("Unknown reservation action.")
    allowed_from, new_status = TRANSITIONS[action]
    allowed_from = (allowed_from,) if isinstance(allowed_from, str) else allowed_from

    is_staff = actor.is_superuser or actor.role in STAFF_ROLES
    if is_staff:
        if getattr(actor, "restaurant_id", None) and actor.restaurant_id != reservation.restaurant_id:
            raise PermissionDenied("Reservation not found.")
    else:
        if action != "cancel" or reservation.user_id != actor.id:
            raise PermissionDenied("You cannot perform this action.")
        if reservation.date < timezone.localtime().date():
            raise BusinessError("This reservation can no longer be changed.")
    if reservation.status not in allowed_from:
        raise BusinessError(f"Cannot {action} a reservation with status {reservation.status}.")
    if action in ("reject", "cancel") and not reason and not is_staff:
        reason = "Cancelled by customer"
    if action == "reject" and not reason:
        raise BusinessError("A reason is required to reject a reservation.")

    reservation.status = new_status
    if reason:
        reservation.status_reason = reason[:255]
    reservation.save(update_fields=["status", "status_reason", "updated_at"])
    title = f"Reservation {new_status.lower()}"
    message = f"Your reservation on {reservation.date} at {reservation.start_time:%H:%M} is {new_status.lower()}."
    if reason and new_status in ("REJECTED", "CANCELLED"):
        message += f" Reason: {reason}"
    _notify_customer(reservation, title, message)
    log_action(actor, f"reservation_{action}", reservation, details={"status": new_status, "reason": reason})
    return reservation
