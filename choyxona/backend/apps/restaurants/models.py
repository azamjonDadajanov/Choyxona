from datetime import datetime, time

from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Restaurant(models.Model):
    name = models.CharField(max_length=150)
    logo = models.ImageField(upload_to="restaurants/", blank=True, null=True)
    logo_url = models.URLField(blank=True, help_text="External logo URL, used if no logo is uploaded.")
    description = models.TextField(blank=True)
    address = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    email = models.EmailField(blank=True)
    working_hours_open = models.TimeField(default=time(9, 0))
    working_hours_close = models.TimeField(default=time(23, 0))
    working_days = models.JSONField(
        default=list, blank=True, help_text="Weekday numbers (0=Monday ... 6=Sunday). Empty means every day."
    )
    is_active = models.BooleanField(default=True, db_index=True)
    currency = models.CharField(max_length=8, default="UZS")
    service_fee_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0, validators=[MinValueValidator(0)])
    settings = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        verbose_name = "Restaurant"
        verbose_name_plural = "Restaurants"

    def __str__(self):
        return self.name

    @property
    def logo_image(self):
        if self.logo:
            return self.logo.url
        return self.logo_url

    def is_within_working_hours(self, start, end):
        """Check a (start, end) time interval against working hours. Overnight hours are supported."""
        opens, closes = self.working_hours_open, self.working_hours_close
        if opens <= closes:
            return start >= opens and end <= closes and start < end
        # Overnight (e.g. 10:00 - 02:00)
        return start >= opens or end <= closes

    def is_open_at(self, moment=None):
        moment = moment or timezone.localtime()
        weekday = moment.weekday()
        if self.working_days and weekday not in self.working_days:
            return False
        current = moment.time()
        opens, closes = self.working_hours_open, self.working_hours_close
        if opens <= closes:
            return opens <= current <= closes
        return current >= opens or current <= closes

    def is_open_now(self):
        return self.is_open_at(datetime.now(timezone.get_current_timezone()))
