from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Category(models.Model):
    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.CASCADE, related_name="menu_categories")
    name = models.CharField(max_length=100)
    name_ru = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    image_url = models.URLField(blank=True)
    sort_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name = "Menu category"
        verbose_name_plural = "Menu categories"
        constraints = [models.UniqueConstraint(fields=["restaurant", "name"], name="unique_category_per_restaurant")]
        indexes = [models.Index(fields=["restaurant", "is_active", "sort_order"])]

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.CASCADE, related_name="menu_items")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="items")
    name = models.CharField(max_length=150, db_index=True)
    name_ru = models.CharField(max_length=150, blank=True)
    description = models.TextField(blank=True)
    description_ru = models.TextField(blank=True)
    price = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    image = models.ImageField(upload_to="menu/", blank=True, null=True)
    image_url = models.URLField(blank=True)
    prep_time_minutes = models.PositiveIntegerField(default=10)
    is_available = models.BooleanField(default=True, db_index=True)
    is_featured = models.BooleanField(default=False)
    rating_avg = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal("0"))
    rating_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category__sort_order", "name"]
        verbose_name = "Menu item"
        verbose_name_plural = "Menu items"
        constraints = [models.UniqueConstraint(fields=["restaurant", "name"], name="unique_menu_item_per_restaurant")]
        indexes = [
            models.Index(fields=["restaurant", "is_available", "category"]),
            models.Index(fields=["restaurant", "is_featured"]),
        ]

    def __str__(self):
        return f"{self.name} - {self.price}"

    @property
    def image_src(self):
        if self.image:
            return self.image.url
        return self.image_url

    @property
    def recipe_cost(self):
        total = Decimal("0")
        for item in self.recipe_items.all():
            total += item.quantity * item.ingredient.purchase_price
        return total.quantize(Decimal("0.01"))

    @property
    def margin(self):
        return (self.price - self.recipe_cost).quantize(Decimal("0.01"))
