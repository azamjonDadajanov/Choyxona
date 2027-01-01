from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class RecipeItem(models.Model):
    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.CASCADE, related_name="recipe_items")
    menu_item = models.ForeignKey("menu.MenuItem", on_delete=models.CASCADE, related_name="recipe_items")
    ingredient = models.ForeignKey("warehouse.Ingredient", on_delete=models.PROTECT, related_name="recipe_usages")
    quantity = models.DecimalField(
        max_digits=12, decimal_places=3, validators=[MinValueValidator(Decimal("0.001"))],
        help_text="Ingredient quantity per one portion.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Recipe item"
        verbose_name_plural = "Recipe items"
        constraints = [
            models.UniqueConstraint(fields=["menu_item", "ingredient"], name="unique_recipe_ingredient"),
        ]
        indexes = [models.Index(fields=["restaurant", "menu_item"])]

    def __str__(self):
        return f"{self.menu_item.name}: {self.quantity} {self.ingredient.unit} {self.ingredient.name}"

    @property
    def cost(self):
        return (self.quantity * self.ingredient.purchase_price).quantize(Decimal("0.01"))


class StockReservation(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Reserved"
        DEDUCTED = "DEDUCTED", "Deducted"
        RELEASED = "RELEASED", "Released"

    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.CASCADE, related_name="stock_reservations")
    order = models.ForeignKey("orders.Order", on_delete=models.CASCADE, related_name="stock_reservations")
    order_item = models.ForeignKey("orders.OrderItem", on_delete=models.CASCADE, related_name="reservations")
    ingredient = models.ForeignKey("warehouse.Ingredient", on_delete=models.PROTECT, related_name="reservations")
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Stock reservation"
        verbose_name_plural = "Stock reservations"
        constraints = [
            models.UniqueConstraint(fields=["order_item", "ingredient"], name="unique_reservation_per_item_ingredient"),
        ]
        indexes = [models.Index(fields=["order", "status"]), models.Index(fields=["ingredient", "status"])]

    def __str__(self):
        return f"Order #{self.order_id} {self.ingredient.name}: {self.quantity} ({self.status})"
