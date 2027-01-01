from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import IngredientViewSet, StockMovementViewSet

router = DefaultRouter()
router.register("warehouse/ingredients", IngredientViewSet, basename="ingredient")
router.register("warehouse/movements", StockMovementViewSet, basename="stock-movement")

urlpatterns = [
    path("", include(router.urls)),
]
