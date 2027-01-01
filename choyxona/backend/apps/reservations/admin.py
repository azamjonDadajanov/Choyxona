from django.contrib import admin

from .models import Reservation


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ["id", "customer_name", "customer_phone", "table", "guests", "date", "start_time", "end_time", "status", "restaurant"]
    list_filter = ["status", "date", "table__table_type", "restaurant"]
    search_fields = ["customer_name", "customer_phone"]
    date_hierarchy = "date"
    list_select_related = ["table", "restaurant", "user"]
    autocomplete_fields = ["table", "restaurant", "user"]
    readonly_fields = ["created_at", "updated_at"]
    fieldsets = (
        ("Customer", {"fields": ("restaurant", "user", "customer_name", "customer_phone", "guests")}),
        ("Booking", {"fields": ("table", "date", "start_time", "end_time", "note")}),
        ("Status", {"fields": ("status", "status_reason", "created_at", "updated_at")}),
    )
