from django.contrib import admin

from .models import Restaurant


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ["name", "phone", "address", "working_hours_open", "working_hours_close", "is_active"]
    list_filter = ["is_active"]
    search_fields = ["name", "address", "phone"]
    list_editable = ["is_active"]
    fieldsets = (
        ("General", {"fields": ("name", "description", "logo", "logo_url", "is_active")}),
        ("Contact", {"fields": ("address", "phone", "email")}),
        ("Schedule", {"fields": ("working_hours_open", "working_hours_close", "working_days")}),
        ("Settings", {"fields": ("currency", "service_fee_percent", "settings")}),
    )
