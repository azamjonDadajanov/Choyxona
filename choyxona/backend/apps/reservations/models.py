from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Reservation(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        CONFIRMED = "CONFIRMED", "Confirmed"
        CANCELLED = "CANCELLED", "Cancelled"
        REJECTED = "REJECTED", "Rejected"
        COMPLETED = "COMPLETED", "Completed"
        NO_SHOW = "NO_SHOW", "No show"

    ACTIVE_STATUSES = ("PENDING", "CONFIRMED")

    restaurant = models.ForeignKey("restaurants.Restaurant", on_delete=models.CASCADE, related_name="reservations")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reservations"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_reservations"
    )
    table = models.ForeignKey("tables.Table", on_delete=models.PROTECT, related_name="reservations")
    customer_name = models.CharField(max_length=150)
    customer_phone = models.CharField(max_length=32)
    guests = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(100)])
    date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING, db_index=True)
    note = models.CharField(max_length=255, blank=True)
    status_reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-start_time"]
        verbose_name = "Reservation"
        verbose_name_plural = "Reservations"
        indexes = [
            models.Index(fields=["restaurant", "date", "status"]),
            models.Index(fields=["table", "date", "start_time"]),
            models.Index(fields=["user", "-date"]),
        ]

    def __str__(self):
        return f"{self.customer_name} - table {self.table.number} on {self.date} {self.start_time:%H:%M}"
