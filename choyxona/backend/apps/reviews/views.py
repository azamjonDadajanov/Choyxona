from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from core.exceptions import BusinessError
from core.mixins import resolve_restaurant
from core.permissions import RolePermission

from . import services
from .models import Review
from .serializers import (
    ReviewCreateSerializer,
    ReviewModerateSerializer,
    ReviewReplySerializer,
    ReviewSerializer,
)

REVIEW_MODERATORS = ("SUPER_ADMIN", "OWNER", "MANAGER")


class ReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    filterset_fields = ["menu_item", "rating", "status", "order"]
    ordering_fields = ["created_at", "rating"]
    ordering = ["-created_at"]

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [AllowAny()]
        if self.action == "create":
            return [IsAuthenticated()]
        self.allowed_roles = REVIEW_MODERATORS
        return [IsAuthenticated(), RolePermission()]

    def _is_moderator(self):
        user = self.request.user
        return bool(
            user.is_authenticated
            and (user.is_superuser or (user.role in REVIEW_MODERATORS and getattr(user, "restaurant_id", None)))
        )

    def get_queryset(self):
        qs = Review.objects.select_related("user", "menu_item", "order", "replied_by", "restaurant").all()
        user = self.request.user
        params = self.request.query_params
        if user.is_authenticated and self._is_moderator():
            if user.is_superuser:
                restaurant = resolve_restaurant(self.request)
                if restaurant:
                    qs = qs.filter(restaurant=restaurant)
            else:
                qs = qs.filter(restaurant_id=user.restaurant_id)
            if params.get("public") == "true":
                qs = qs.filter(status=Review.Status.APPROVED)
            if params.get("mine") == "true":
                qs = qs.filter(user=user)
        else:
            restaurant = resolve_restaurant(self.request)
            if restaurant is None:
                return qs.none()
            qs = qs.filter(restaurant=restaurant)
            if user.is_authenticated and params.get("mine") == "true":
                qs = qs.filter(user=user)
            elif user.is_authenticated:
                qs = qs.filter(Q(status=Review.Status.APPROVED) | Q(user=user))
            else:
                qs = qs.filter(status=Review.Status.APPROVED)
        review_type = params.get("type")
        if review_type == "restaurant":
            qs = qs.filter(menu_item__isnull=True)
        elif review_type == "item":
            qs = qs.filter(menu_item__isnull=False)
        return qs

    @extend_schema(request=ReviewCreateSerializer, responses={201: ReviewSerializer})
    def create(self, request, *args, **kwargs):
        serializer = ReviewCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        review = services.create_review(
            request.user, data["order"], data["rating"], data.get("comment", ""), data.get("menu_item")
        )
        review = self.get_queryset().model.objects.select_related("user", "menu_item", "replied_by").get(pk=review.pk)
        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)

    @extend_schema(request=ReviewReplySerializer, responses={200: ReviewSerializer})
    @action(detail=True, methods=["post"])
    def reply(self, request, pk=None):
        review = self.get_object()
        self._check_moderator_scope(review)
        serializer = ReviewReplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = services.reply_to_review(review.pk, serializer.validated_data["reply"], request.user)
        return Response(ReviewSerializer(review).data)

    @extend_schema(request=ReviewModerateSerializer, responses={200: ReviewSerializer})
    @action(detail=True, methods=["post"])
    def moderate(self, request, pk=None):
        review = self.get_object()
        self._check_moderator_scope(review)
        serializer = ReviewModerateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        review = services.set_review_status(review.pk, serializer.validated_data["status"], request.user)
        return Response(ReviewSerializer(review).data)

    def _check_moderator_scope(self, review):
        user = self.request.user
        if not user.is_superuser and review.restaurant_id != getattr(user, "restaurant_id", None):
            raise BusinessError("Review not found.")

    def perform_destroy(self, instance):
        user = self.request.user
        if not (user.is_superuser or (user.role in REVIEW_MODERATORS and instance.restaurant_id == user.restaurant_id)):
            raise BusinessError("You cannot delete this review.")
        menu_item = instance.menu_item
        instance.delete()
        services.recompute_menu_item_rating(menu_item)
