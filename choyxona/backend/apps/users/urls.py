from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ChangePasswordView,
    MeView,
    ProfileView,
    StaffPermissionOptionsView,
    StaffViewSet,
    TelegramLinkCodeView,
    TelegramUnlinkView,
)

router = DefaultRouter()
router.register("users/staff", StaffViewSet, basename="staff")

urlpatterns = [
    path("users/me/", MeView.as_view(), name="me"),
    path("users/profile/", ProfileView.as_view(), name="profile"),
    path("users/change-password/", ChangePasswordView.as_view(), name="change-password"),
    path("users/telegram/link-code/", TelegramLinkCodeView.as_view(), name="telegram-link-code"),
    path("users/telegram/unlink/", TelegramUnlinkView.as_view(), name="telegram-unlink"),
    path("users/staff/role-options/", StaffPermissionOptionsView.as_view(), name="staff-role-options"),
    path("", include(router.urls)),
]
