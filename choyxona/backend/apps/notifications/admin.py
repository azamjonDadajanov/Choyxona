from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ["title", "user", "notification_type", "restaurant", "is_read", "created_at"]
    list_filter = ["notification_type", "is_read", "restaurant", "created_at"]
    search_fields = ["title", "message", "user__email"]
    list_select_related = ["user", "restaurant"]
    autocomplete_fields = ["user", "restaurant"]
    readonly_fields = ["created_at", "read_at"]
    actions = ["mark_as_read"]

    @admin.action(description="Mark selected notifications as read")
    def mark_as_read(self, request, queryset):
        from django.utils import timezone

        queryset.update(is_read=True, read_at=timezone.now())
