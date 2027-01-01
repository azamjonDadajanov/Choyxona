"""Stock operations. All functions are atomic and lock ingredient rows."""
import logging
from decimal import Decimal, InvalidOperation

from django.db import transaction

from core.exceptions import BusinessError

from .models import Ingredient, StockMovement

logger = logging.getLogger(__name__)
ZERO = Decimal("0")
QUANT = Decimal("0.001")


def to_decimal(value, field="value"):
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise BusinessError(f"{field} must be a valid number.")


def _lock_ingredient(ingredient_id):
    try:
        return Ingredient.objects.select_for_update().get(pk=ingredient_id)
    except Ingredient.DoesNotExist:
        raise BusinessError("Ingredient not found.")


def _after_change(ingredient):
    from apps.notifications.services import notify_low_stock

    try:
        notify_low_stock(ingredient)
    except Exception:  # notifications must never break stock operations
        logger.exception("Low-stock notification failed for ingredient %s", ingredient.pk)


@transaction.atomic
def receive_stock(ingredient_id, quantity, unit_cost=None, user=None, note="", order=None):
    ingredient = _lock_ingredient(ingredient_id)
    qty = to_decimal(quantity, "Quantity")
    if qty <= ZERO:
        raise BusinessError("Quantity must be greater than zero.")
    cost = ingredient.purchase_price if unit_cost in (None, "") else to_decimal(unit_cost, "Unit cost")
    if cost < ZERO:
        raise BusinessError("Unit cost cannot be negative.")

    old_stock = ingredient.current_stock
    new_stock = old_stock + qty
    if new_stock > ZERO and quantity not in (None, ""):
        weighted = (old_stock * ingredient.purchase_price + qty * cost) / new_stock
        ingredient.purchase_price = weighted.quantize(Decimal("0.01"))
    ingredient.current_stock = new_stock
    ingredient.save(update_fields=["current_stock", "purchase_price", "updated_at"])

    movement = StockMovement.objects.create(
        restaurant=ingredient.restaurant,
        ingredient=ingredient,
        movement_type=StockMovement.Type.IN,
        quantity=qty,
        stock_after=new_stock,
        unit_cost=cost,
        note=note,
        order=order,
        created_by=user if getattr(user, "is_authenticated", False) else None,
    )
    _after_change(ingredient)
    return movement


def _outflow(ingredient_id, quantity, movement_type, user=None, note="", order=None, allow_reserved=False):
    ingredient = _lock_ingredient(ingredient_id)
    qty = to_decimal(quantity, "Quantity")
    if qty <= ZERO:
        raise BusinessError("Quantity must be greater than zero.")
    available = ingredient.current_stock if allow_reserved else ingredient.available_stock
    if qty > available:
        raise BusinessError(
            f"Not enough stock for {ingredient.name}. Available: {available} {ingredient.unit}."
        )
    ingredient.current_stock = ingredient.current_stock - qty
    ingredient.save(update_fields=["current_stock", "updated_at"])
    movement = StockMovement.objects.create(
        restaurant=ingredient.restaurant,
        ingredient=ingredient,
        movement_type=movement_type,
        quantity=qty,
        stock_after=ingredient.current_stock,
        note=note,
        order=order,
        created_by=user if getattr(user, "is_authenticated", False) else None,
    )
    _after_change(ingredient)
    return movement


@transaction.atomic
def write_off_stock(ingredient_id, quantity, user=None, note="", movement_type=StockMovement.Type.OUT):
    if movement_type not in (StockMovement.Type.OUT, StockMovement.Type.WASTE):
        raise BusinessError("Invalid write-off type.")
    return _outflow(ingredient_id, quantity, movement_type, user=user, note=note)


@transaction.atomic
def adjust_stock(ingredient_id, new_stock, user=None, note=""):
    ingredient = _lock_ingredient(ingredient_id)
    target = to_decimal(new_stock, "Stock")
    if target < ZERO:
        raise BusinessError("Stock cannot be negative.")
    if target < ingredient.reserved_stock:
        raise BusinessError(
            f"Stock cannot be lower than reserved stock ({ingredient.reserved_stock} {ingredient.unit})."
        )
    delta = target - ingredient.current_stock
    if delta == ZERO:
        raise BusinessError("New stock equals current stock.")
    ingredient.current_stock = target
    ingredient.save(update_fields=["current_stock", "updated_at"])
    movement = StockMovement.objects.create(
        restaurant=ingredient.restaurant,
        ingredient=ingredient,
        movement_type=StockMovement.Type.ADJUSTMENT,
        quantity=delta,
        stock_after=target,
        note=note,
        created_by=user if getattr(user, "is_authenticated", False) else None,
    )
    _after_change(ingredient)
    return movement
