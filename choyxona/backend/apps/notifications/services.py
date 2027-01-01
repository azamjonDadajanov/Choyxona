import logging

from django.conf import settings
from django.utils import timezone

from .models import Notification
from .telegram import send_telegram_message

logger = logging.getLogger(__name__)


def create_notification(user, notification_type, title, message="", data=None, restaurant=None, reply_markup=None):
    """Create an in-app notification and mirror it to Telegram when linked."""
    notification = Notification.objects.create(
        restaurant=restaurant or getattr(user, "restaurant", None),
        user=user,
        notification_type=notification_type,
        title=title,
        message=message,
        data=data or {},
    )
    if getattr(settings, "TELEGRAM_NOTIFICATIONS_ENABLED", False) and user.telegram_id:
        text = f"{title}\n{message}" if message else title
        send_telegram_message(user.telegram_id, text, reply_markup=reply_markup)
    return notification


def notify_roles(restaurant, roles, notification_type, title, message="", data=None, markup_factory=None):
    """Notify all active staff of a restaurant that have one of the given roles.

    When Telegram notifications are on, the configured TELEGRAM_ADMIN_CHAT_ID also
    receives the alert (unless that chat is already a linked staff user's chat).
    """
    from apps.users.models import User

    users = list(User.objects.filter(restaurant=restaurant, role__in=list(roles), is_active=True))
    created = []
    for user in users:
        markup = markup_factory(user) if markup_factory else None
        created.append(
            create_notification(
                user, notification_type, title, message, data=data, restaurant=restaurant, reply_markup=markup
            )
        )
    admin_chat_id = str(getattr(settings, "TELEGRAM_ADMIN_CHAT_ID", "") or "").strip()
    if getattr(settings, "TELEGRAM_NOTIFICATIONS_ENABLED", False) and admin_chat_id:
        linked_ids = {str(user.telegram_id) for user in users if user.telegram_id}
        if admin_chat_id not in linked_ids:
            text = f"{title}\n{message}" if message else title
            markup = markup_factory(None) if markup_factory else None
            send_telegram_message(admin_chat_id, text, reply_markup=markup)
    return created


def notify_low_stock(ingredient):
    """Create one unread low-stock alert per ingredient until it is read."""
    from apps.users.models import User

    if not ingredient.is_active:
        return None
    from decimal import Decimal

    if ingredient.available_stock > ingredient.min_stock:
        return None
    exists = Notification.objects.filter(
        notification_type=Notification.Type.LOW_STOCK,
        is_read=False,
        data__ingredient_id=ingredient.id,
    ).exists()
    if exists:
        return None
    roles = [User.Role.OWNER, User.Role.MANAGER, User.Role.WAREHOUSE_MANAGER]
    title = f"Low stock: {ingredient.name}"
    message = (
        f"{ingredient.name}: available {ingredient.available_stock} {ingredient.unit}, "
        f"minimum {ingredient.min_stock} {ingredient.unit}."
    )
    return notify_roles(
        ingredient.restaurant,
        roles,
        Notification.Type.LOW_STOCK,
        title,
        message,
        data={"ingredient_id": ingredient.id, "available": str(ingredient.available_stock)},
    )


def order_admin_markup(order_id):
    return {
        "inline_keyboard": [
            [
                {"text": "✅ Accept", "callback_data": f"order:accept:{order_id}"},
                {"text": "❌ Reject", "callback_data": f"order:reject:{order_id}"},
            ]
        ]
    }


def reservation_admin_markup(reservation_id):
    return {
        "inline_keyboard": [
            [
                {"text": "✅ Confirm", "callback_data": f"reservation:confirm:{reservation_id}"},
                {"text": "❌ Reject", "callback_data": f"reservation:reject:{reservation_id}"},
            ]
        ]
    }


def mark_read(notification):
    if not notification.is_read:
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=["is_read", "read_at"])
