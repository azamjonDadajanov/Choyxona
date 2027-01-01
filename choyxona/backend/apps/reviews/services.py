from decimal import Decimal

from django.db import transaction
from django.db.models import Avg, Count
from django.utils import timezone

from apps.menu.models import MenuItem
from apps.orders.models import Order
from core.exceptions import BusinessError

from .models import Review


def recompute_menu_item_rating(menu_item):
    if menu_item is None:
        return
    stats = Review.objects.filter(menu_item=menu_item, status=Review.Status.APPROVED).aggregate(
        avg=Avg("rating"), count=Count("id")
    )
    avg = Decimal(str(round(float(stats["avg"] or 0), 2)))
    MenuItem.objects.filter(pk=menu_item.pk).update(rating_avg=avg, rating_count=stats["count"] or 0)


@transaction.atomic
def create_review(user, order_id, rating, comment="", menu_item_id=None):
    try:
        order = Order.objects.select_related("restaurant").get(pk=order_id)
    except Order.DoesNotExist:
        raise BusinessError("Order not found.")
    if order.customer_id != user.id:
        raise BusinessError("You can review only your own orders.")
    if order.status != Order.Status.COMPLETED:
        raise BusinessError("Only completed orders can be reviewed.")
    if rating not in (1, 2, 3, 4, 5):
        raise BusinessError("Rating must be between 1 and 5.")
    menu_item = None
    if menu_item_id:
        menu_item = MenuItem.objects.filter(pk=menu_item_id, restaurant_id=order.restaurant_id).first()
        if menu_item is None:
            raise BusinessError("Menu item not found.")
        if not order.items.filter(menu_item=menu_item).exists():
            raise BusinessError("You can review only items from this order.")
    if Review.objects.filter(user=user, order=order, menu_item=menu_item).exists():
        raise BusinessError("You have already reviewed this.")
    review = Review.objects.create(
        restaurant=order.restaurant,
        user=user,
        order=order,
        menu_item=menu_item,
        rating=rating,
        comment=(comment or "").strip(),
        status=Review.Status.APPROVED,
    )
    recompute_menu_item_rating(menu_item)
    return review


@transaction.atomic
def set_review_status(review_id, new_status, actor):
    if new_status not in (Review.Status.APPROVED, Review.Status.REJECTED, Review.Status.PENDING):
        raise BusinessError("Invalid review status.")
    review = Review.objects.select_for_update().select_related("menu_item").get(pk=review_id)
    review.status = new_status
    review.save(update_fields=["status", "updated_at"])
    recompute_menu_item_rating(review.menu_item)
    return review


@transaction.atomic
def reply_to_review(review_id, reply, actor):
    reply = (reply or "").strip()
    if not reply:
        raise BusinessError("Reply text is required.")
    review = Review.objects.select_for_update().get(pk=review_id)
    review.admin_reply = reply
    review.replied_by = actor
    review.replied_at = timezone.now()
    review.save(update_fields=["admin_reply", "replied_by", "replied_at", "updated_at"])
    return review
