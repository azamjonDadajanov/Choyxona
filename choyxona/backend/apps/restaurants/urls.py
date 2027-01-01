from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CurrentRestaurantView, RestaurantViewSet

router = DefaultRouter()
router.register("restaurants", RestaurantViewSet, basename="restaurant")

urlpatterns = [
    path("restaurants/current/", CurrentRestaurantView.as_view(), name="restaurant-current"),
    path("", include(router.urls)),
]
