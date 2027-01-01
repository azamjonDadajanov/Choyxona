from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserCreationForm, UserChangeForm

from .models import User


class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("email", "username", "role", "restaurant")


class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    model = User
    list_display = ["email", "full_name", "role", "restaurant", "phone", "is_active", "telegram_id", "date_joined"]
    list_filter = ["role", "is_active", "is_staff", "restaurant"]
    search_fields = ["email", "first_name", "last_name", "phone", "telegram_id"]
    ordering = ["-date_joined"]
    list_select_related = ["restaurant"]
    readonly_fields = ["date_joined", "last_login", "telegram_link_expires"]
    fieldsets = (
        (None, {"fields": ("email", "username", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name", "phone", "avatar", "language")}),
        ("Role and restaurant", {"fields": ("role", "restaurant", "is_active", "is_staff", "is_superuser")}),
        ("Telegram", {"fields": ("telegram_id", "telegram_username", "telegram_link_code", "telegram_link_expires")}),
        ("Permissions", {"fields": ("groups", "user_permissions")}),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "username", "role", "restaurant", "password1", "password2", "is_staff", "is_active"),
            },
        ),
    )
