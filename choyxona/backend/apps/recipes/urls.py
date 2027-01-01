from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import RecipeItemViewSet, StockReservationViewSet

router = DefaultRouter()
router.register("recipes", RecipeItemViewSet, basename="recipe-item")
router.register("stock-reservations", StockReservationViewSet, basename="stock-reservation")

urlpatterns = [
    path("", include(router.urls)),
]
