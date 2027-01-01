"""Stock reservation and deduction for orders.

Rules:
- Accepting an order reserves ingredients (current_stock stays, reserved_stock grows).
- Starting preparation deducts reserved ingredients and writes stock movements.
- Cancelling before preparation releases reservations.
- Every operation locks the order item rows through the ingredient rows in a fixed order
  to avoid deadlocks and duplicate deductions.
"""
from decimal import Decimal

from django.db import transaction

from apps.warehouse.models import Ingredient, StockMovement
from core.exceptions import BusinessError

from .models import RecipeItem, StockReservation


def _order_item_requirements(order):
    """Return list of (order_item, ingredient_id, quantity) for all recipe-backed items."""
    items = list(order.items.all())
    menu_item_ids = [item.menu_item_id for item in items if item.menu_item_id]
    recipes = RecipeItem.objects.filter(menu_item_id__in=menu_item_ids)
    by_menu_item = {}
    for recipe in recipes:
        by_menu_item.setdefault(recipe.menu_item_id, []).append(recipe)
    requirements = []
    for item in items:
        for recipe in by_menu_item.get(item.menu_item_id, []):
            requirements.append((item, recipe.ingredient_id, recipe.quantity * item.quantity))
    return requirements


@transaction.atomic
def reserve_order_stock(order):
    """Reserve stock for an order. Idempotent: returns [] if reservations already exist."""
    if StockReservation.objects.filter(order=order, status=StockReservation.Status.ACTIVE).exists():
        return []
    requirements = _order_item_requirements(order)
    if not requirements:
        return []

    totals = {}
    for _item, ingredient_id, qty in requirements:
        totals[ingredient_id] = totals.get(ingredient_id, Decimal("0")) + qty

    ingredients = {
        ing.id: ing
        for ing in Ingredient.objects.select_for_update().filter(id__in=sorted(totals)).order_by("id")
    }
    for ingredient_id in sorted(totals):
        ingredient = ingredients.get(ingredient_id)
        if ingredient is None:
            raise BusinessError("An ingredient from the recipe no longer exists.")
        needed = totals[ingredient_id]
        if ingredient.available_stock < needed:
            raise BusinessError(
                f"Not enough stock for {ingredient.name}: need {needed} {ingredient.unit}, "
                f"available {ingredient.available_stock} {ingredient.unit}."
            )

    reservations = []
    for _item, ingredient_id, qty in requirements:
        ingredient = ingredients[ingredient_id]
        ingredient.reserved_stock = ingredient.reserved_stock + qty
        ingredient.save(update_fields=["reserved_stock", "updated_at"])

    for item, ingredient_id, qty in requirements:
        reservations.append(
            StockReservation(
                restaurant=order.restaurant,
                order=order,
                order_item=item,
                ingredient_id=ingredient_id,
                quantity=qty,
                status=StockReservation.Status.ACTIVE,
            )
        )
    StockReservation.objects.bulk_create(reservations)
    return reservations


@transaction.atomic
def deduct_order_stock(order, user=None):
    """Deduct reserved ingredients when preparation starts. Idempotent."""
    reservations = list(
        StockReservation.objects.select_for_update()
        .filter(order=order, status=StockReservation.Status.ACTIVE)
        .select_related("ingredient")
        .order_by("ingredient_id", "id")
    )
    if not reservations:
        return []

    totals = {}
    for reservation in reservations:
        totals[reservation.ingredient_id] = totals.get(reservation.ingredient_id, Decimal("0")) + reservation.quantity

    locked = {
        ing.id: ing
        for ing in Ingredient.objects.select_for_update().filter(id__in=sorted(totals)).order_by("id")
    }
    for ingredient_id in sorted(totals):
        ingredient = locked[ingredient_id]
        qty = totals[ingredient_id]
        if ingredient.current_stock < qty:
            raise BusinessError(
                f"Not enough stock for {ingredient.name}: need {qty} {ingredient.unit}, "
                f"current stock {ingredient.current_stock} {ingredient.unit}."
            )
        reserved = max(Decimal("0"), ingredient.reserved_stock - qty)
        ingredient.current_stock = ingredient.current_stock - qty
        ingredient.reserved_stock = reserved
        ingredient.save(update_fields=["current_stock", "reserved_stock", "updated_at"])
        StockMovement.objects.create(
            restaurant=order.restaurant,
            ingredient=ingredient,
            movement_type=StockMovement.Type.ORDER_DEDUCT,
            quantity=qty,
            stock_after=ingredient.current_stock,
            note=f"Order #{order.pk} preparation",
            order=order,
            created_by=user if getattr(user, "is_authenticated", False) else None,
        )

    StockReservation.objects.filter(pk__in=[r.pk for r in reservations]).update(
        status=StockReservation.Status.DEDUCTED
    )
    return reservations


@transaction.atomic
def release_order_stock(order, user=None):
    """Release active reservations (cancel/reject before preparation). Idempotent."""
    reservations = list(
        StockReservation.objects.select_for_update()
        .filter(order=order, status=StockReservation.Status.ACTIVE)
        .select_related("ingredient")
        .order_by("ingredient_id", "id")
    )
    if not reservations:
        return []

    totals = {}
    for reservation in reservations:
        totals[reservation.ingredient_id] = totals.get(reservation.ingredient_id, Decimal("0")) + reservation.quantity

    locked = {
        ing.id: ing
        for ing in Ingredient.objects.select_for_update().filter(id__in=sorted(totals)).order_by("id")
    }
    for ingredient_id in sorted(totals):
        ingredient = locked[ingredient_id]
        qty = totals[ingredient_id]
        new_reserved = max(Decimal("0"), ingredient.reserved_stock - qty)
        actual_release = ingredient.reserved_stock - new_reserved
        ingredient.reserved_stock = new_reserved
        ingredient.save(update_fields=["reserved_stock", "updated_at"])
        StockMovement.objects.create(
            restaurant=order.restaurant,
            ingredient=ingredient,
            movement_type=StockMovement.Type.ORDER_RELEASE,
            quantity=actual_release,
            stock_after=ingredient.current_stock,
            note=f"Order #{order.pk} reservation released",
            order=order,
            created_by=user if getattr(user, "is_authenticated", False) else None,
        )

    StockReservation.objects.filter(pk__in=[r.pk for r in reservations]).update(
        status=StockReservation.Status.RELEASED
    )
    return reservations
