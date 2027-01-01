from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q


class Ingredient(models.Model):
    class Unit(models.TextChoices):
        KG = "KG", "kg"
        G = "G", "g"
        L = "L", "L"
        ML = "ML", "ml"
        PCS = "PCS", "pcs"

    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.CASCADE, related_name="ingredients")
    name = models.CharField(max_length=150, db_index=True)
    unit = models.CharField(max_length=8, choices=Unit.choices, default=Unit.KG)
    current_stock = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0"), validators=[MinValueValidator(0)])
    reserved_stock = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0"), validators=[MinValueValidator(0)])
    min_stock = models.DecimalField(max_digits=14, decimal_places=3, default=Decimal("0"), validators=[MinValueValidator(0)])
    purchase_price = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0"), validators=[MinValueValidator(0)],
        help_text="Average purchase price per unit.",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Ingredient"
        verbose_name_plural = "Ingredients"
        constraints = [
            models.UniqueConstraint(fields=["restaurant", "name"], name="unique_ingredient_per_restaurant"),
            models.CheckConstraint(check=Q(current_stock__gte=0), name="ingredient_stock_non_negative"),
            models.CheckConstraint(check=Q(reserved_stock__gte=0), name="ingredient_reserved_non_negative"),
        ]
        indexes = [models.Index(fields=["restaurant", "name"])]

    def __str__(self):
        return f"{self.name} ({self.current_stock} {self.unit})"

    @property
    def available_stock(self):
        return self.current_stock - self.reserved_stock

    @property
    def is_low_stock(self):
        return self.available_stock <= self.min_stock

    @property
    def stock_value(self):
        return (self.current_stock * self.purchase_price).quantize(Decimal("0.01"))


class StockMovement(models.Model):
    class Type(models.TextChoices):
        IN = "IN", "Stock in"
        OUT = "OUT", "Stock out"
        WASTE = "WASTE", "Waste"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"
        ORDER_DEDUCT = "ORDER_DEDUCT", "Order deduction"
        ORDER_RELEASE = "ORDER_RELEASE", "Reservation release"

    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.CASCADE, related_name="stock_movements")
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT, related_name="movements")
    movement_type = models.CharField(max_length=16, choices=Type.choices, db_index=True)
    quantity = models.DecimalField(max_digits=14, decimal_places=3, help_text="Positive for inflow, negative only for adjustments.")
    stock_after = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    note = models.CharField(max_length=255, blank=True)
    order = models.ForeignKey(
        "orders.Order", on_delete=models.SET_NULL, null=True, blank=True, related_name="stock_movements"
    )
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Stock movement"
        verbose_name_plural = "Stock movements"
        indexes = [
            models.Index(fields=["restaurant", "ingredient", "-created_at"]),
            models.Index(fields=["restaurant", "movement_type", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.get_movement_type_display()} {self.quantity} {self.ingredient.unit} of {self.ingredient.name}"
