from django.db.models import Q
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from core.audit import log_action
from core.permissions import RolePermission
from core.exceptions import BusinessError

from .models import User
from .serializers import (
    LoginSerializer,
    LogoutSerializer,
    ProfileSerializer,
    RegisterSerializer,
    StaffSerializer,
    UserSerializer,
)


class RegisterView(APIView):
    permission_classes = [AllowAny]
    serializer_class = RegisterSerializer

    @extend_schema(request=RegisterSerializer, responses={201: UserSerializer})
    def post(self, request):
        serializer = RegisterSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        tokens = LoginSerializer.tokens_for(user)
        log_action(user, "register", user, request=request)
        return Response({"user": UserSerializer(user).data, **tokens}, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    serializer_class = LoginSerializer

    @extend_schema(request=LoginSerializer)
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        log_action(user, "login", user, request=request)
        return Response({"user": UserSerializer(user, context={"request": request}).data, **LoginSerializer.tokens_for(user)})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = LogoutSerializer

    @extend_schema(request=LogoutSerializer)
    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_action(request.user, "logout", request.user, request=request)
        return Response({"detail": "Logged out."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user, context={"request": request}).data)


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]
    serializer_class = ProfileSerializer

    def get(self, request):
        return Response(ProfileSerializer(request.user, context={"request": request}).data)

    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        log_action(request.user, "update", request.user, request=request)
        return Response(serializer.data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        current = request.data.get("current_password", "")
        new = request.data.get("new_password", "")
        if not request.user.check_password(current):
            raise BusinessError("Current password is incorrect.")
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError as DjangoValidationError

        try:
            validate_password(new, request.user)
        except DjangoValidationError as exc:
            return Response({"detail": exc.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(new)
        request.user.save(update_fields=["password"])
        log_action(request.user, "change_password", request.user, request=request)
        return Response({"detail": "Password changed."})


class TelegramLinkCodeView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.telegram_id:
            raise BusinessError("Telegram account is already linked. Unlink it first.")
        code = user.generate_telegram_link_code()
        return Response({"code": code, "expires_at": user.telegram_link_expires})


class TelegramUnlinkView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.user.telegram_id = None
        request.user.telegram_username = ""
        request.user.save(update_fields=["telegram_id", "telegram_username"])
        return Response({"detail": "Telegram account unlinked."})


class StaffViewSet(viewsets.ModelViewSet):
    serializer_class = StaffSerializer
    permission_classes = [IsAuthenticated, RolePermission]
    allowed_roles = ("SUPER_ADMIN", "OWNER", "MANAGER")
    search_fields = ["email", "first_name", "last_name", "phone"]
    filterset_fields = ["role", "is_active"]

    def get_queryset(self):
        qs = User.objects.select_related("restaurant").exclude(role=User.Role.CUSTOMER)
        user = self.request.user
        if user.is_superuser:
            requested = self.request.query_params.get("restaurant")
            if requested:
                qs = qs.filter(restaurant_id=requested)
            return qs
        if user.restaurant_id is None:
            return qs.none()
        return qs.filter(restaurant_id=user.restaurant_id)

    def perform_create(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, "create", instance, details={"role": instance.role}, request=self.request)

    def perform_update(self, serializer):
        instance = serializer.save()
        log_action(self.request.user, "update", instance, details={"role": instance.role, "is_active": instance.is_active}, request=self.request)

    def perform_destroy(self, instance):
        if instance == self.request.user:
            raise BusinessError("You cannot delete your own account.")
        log_action(self.request.user, "delete", instance, details={"email": instance.email}, request=self.request)
        instance.is_active = False
        instance.save(update_fields=["is_active"])


class StaffPermissionOptionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        if user.is_superuser:
            choices = [c[0] for c in User.Role.choices if c[0] != User.Role.CUSTOMER]
        else:
            choices = sorted(StaffSerializer.ALLOWED_BY_REQUESTER.get(user.role, set()))
        return Response({"roles": choices})
