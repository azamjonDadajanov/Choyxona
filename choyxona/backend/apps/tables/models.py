from django.db import models


class Table(models.Model):
    class Type(models.TextChoices):
        REGULAR = "REGULAR", "Regular"
        VIP = "VIP", "VIP"
        PRIVATE_ROOM = "PRIVATE_ROOM", "Private room"
        OUTDOOR = "OUTDOOR", "Outdoor"

    class Status(models.TextChoices):
        FREE = "FREE", "Free"
        OCCUPIED = "OCCUPIED", "Occupied"
        RESERVED = "RESERVED", "Reserved"
        INACTIVE = "INACTIVE", "Inactive"

    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.CASCADE, related_name="tables")
    number = models.CharField(max_length=16)
    capacity = models.PositiveSmallIntegerField(default=4)
    table_type = models.CharField(max_length=16, choices=Type.choices, default=Type.REGULAR)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.FREE, db_index=True)
    description = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["number"]
        verbose_name = "Table"
        verbose_name_plural = "Tables"
        constraints = [models.UniqueConstraint(fields=["restaurant", "number"], name="unique_table_number")]
        indexes = [models.Index(fields=["restaurant", "status", "is_active"])]

    def __str__(self):
        return f"Table {self.number} ({self.get_table_type_display()}, {self.capacity} seats)"

    @property
    def is_available(self):
        return self.is_active and self.status in (self.Status.FREE, self.Status.RESERVED)
