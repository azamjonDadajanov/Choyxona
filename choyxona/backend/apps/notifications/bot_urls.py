from django.urls import path

from . import bot_views as v

urlpatterns = [
    path("link/", v.LinkAccountView.as_view(), name="bot-link"),
    path("me/", v.MeView.as_view(), name="bot-me"),
    path("restaurant/", v.RestaurantInfoView.as_view(), name="bot-restaurant"),
    path("menu/", v.MenuView.as_view(), name="bot-menu"),
    path("tables/", v.BotTablesAvailableView.as_view(), name="bot-tables"),
    path("orders/", v.BotOrderListView.as_view(), name="bot-orders"),
    path("orders/<int:pk>/", v.BotOrderDetailView.as_view(), name="bot-order-detail"),
    path("orders/<int:pk>/cancel/", v.BotOrderCancelView.as_view(), name="bot-order-cancel"),
    path("reservations/", v.BotReservationListView.as_view(), name="bot-reservations"),
    path("reservations/<int:pk>/cancel/", v.BotReservationCancelView.as_view(), name="bot-reservation-cancel"),
    path("reviews/", v.BotReviewCreateView.as_view(), name="bot-reviews"),
    path("admin/orders/", v.BotAdminOrderListView.as_view(), name="bot-admin-orders"),
    path("admin/orders/<int:pk>/transition/", v.BotAdminOrderTransitionView.as_view(), name="bot-admin-order-transition"),
    path("admin/reservations/", v.BotAdminReservationListView.as_view(), name="bot-admin-reservations"),
    path("admin/reservations/<int:pk>/transition/", v.BotAdminReservationTransitionView.as_view(), name="bot-admin-reservation-transition"),
    path("admin/summary/", v.BotAdminSummaryView.as_view(), name="bot-admin-summary"),
    path("admin/low-stock/", v.BotAdminLowStockView.as_view(), name="bot-admin-low-stock"),
]
