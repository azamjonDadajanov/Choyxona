from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    restaurant_name = serializers.CharField(source="restaurant.name", read_only=True, default=None)
    avatar_url = serializers.SerializerMethodField()
    role_display = serializers.CharField(source="get_role_display", read_only=True)
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "email", "username", "first_name", "last_name", "full_name", "phone", "role", "role_display",
            "restaurant", "restaurant_name", "avatar", "avatar_url", "language", "telegram_id", "telegram_username",
            "is_active", "date_joined", "permissions",
        ]
        read_only_fields = ["id", "email", "role", "restaurant", "date_joined", "telegram_id", "is_active"]
        extra_kwargs = {"avatar": {"write_only": True, "required": False}}

    def get_avatar_url(self, obj):
        if not obj.avatar:
            return None
        request = self.context.get("request")
        url = obj.avatar.url
        return request.build_absolute_uri(url) if request else url

    def get_permissions(self, obj):
        return {
            "is_staff": obj.is_staff_role,
            "is_management": obj.is_management,
            "role": obj.role,
        }


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    restaurant = serializers.IntegerField(required=False, write_only=True)

    class Meta:
        model = User
        fields = ["email", "password", "password_confirm", "first_name", "last_name", "phone", "language", "restaurant"]

    def validate_restaurant(self, value):
        from apps.restaurants.models import Restaurant

        if value is not None and not Restaurant.objects.filter(pk=value, is_active=True).exists():
            raise serializers.ValidationError("Restaurant not found.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs.pop("password_confirm"):
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password")
        restaurant_id = validated_data.pop("restaurant", None)
        from apps.restaurants.models import Restaurant

        if restaurant_id is not None:
            restaurant = Restaurant.objects.filter(pk=restaurant_id, is_active=True).first()
        else:
            restaurant = Restaurant.objects.filter(is_active=True).order_by("id").first()
        if "email" in validated_data:
            validated_data["email"] = validated_data["email"].lower()
        user = User.objects.create_user(password=password, restaurant=restaurant, **validated_data)
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        request = self.context.get("request")
        user = authenticate(request=request, username=attrs["email"].lower(), password=attrs["password"])
        if user is None:
            raise serializers.ValidationError({"detail": "Invalid email or password."})
        if not user.is_active:
            raise serializers.ValidationError({"detail": "This account is disabled."})
        attrs["user"] = user
        return attrs

    @staticmethod
    def tokens_for(user):
        refresh = RefreshToken.for_user(user)
        return {"access": str(refresh.access_token), "refresh": str(refresh)}


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()

    def save(self, **kwargs):
        try:
            token = RefreshToken(self.validated_data["refresh"])
            token.blacklist()
        except Exception:
            raise serializers.ValidationError({"refresh": "Invalid or expired refresh token."})


class ProfileSerializer(serializers.ModelSerializer):
    avatar_url = serializers.SerializerMethodField(read_only=True)
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id", "email", "first_name", "last_name", "full_name", "phone", "language",
            "avatar", "avatar_url", "telegram_id", "telegram_username", "telegram_link_code", "date_joined",
        ]
        read_only_fields = ["id", "email", "telegram_id", "telegram_username", "telegram_link_code", "date_joined"]
        extra_kwargs = {"avatar": {"write_only": True, "required": False}}

    def get_avatar_url(self, obj):
        if not obj.avatar:
            return None
        request = self.context.get("request")
        url = obj.avatar.url
        return request.build_absolute_uri(url) if request else url


class StaffSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, validators=[validate_password])
    full_name = serializers.CharField(read_only=True)
    restaurant_name = serializers.CharField(source="restaurant.name", read_only=True, default=None)

    class Meta:
        model = User
        fields = [
            "id", "email", "first_name", "last_name", "full_name", "phone", "role", "is_active",
            "restaurant", "restaurant_name", "password", "date_joined", "language",
        ]
        read_only_fields = ["id", "restaurant", "date_joined"]
        extra_kwargs = {"email": {"required": False}, "is_active": {"default": True}}

    ALLOWED_BY_REQUESTER = {
        User.Role.SUPER_ADMIN: {choice[0] for choice in User.Role.choices if choice[0] != User.Role.SUPER_ADMIN}
        | {User.Role.SUPER_ADMIN},
        User.Role.OWNER: {
            User.Role.OWNER, User.Role.MANAGER, User.Role.WAITER, User.Role.COOK,
            User.Role.CASHIER, User.Role.WAREHOUSE_MANAGER,
        },
        User.Role.MANAGER: {
            User.Role.WAITER, User.Role.COOK, User.Role.CASHIER, User.Role.WAREHOUSE_MANAGER,
        },
    }

    def validate_role(self, value):
        requester = self.context["request"].user
        if requester.is_superuser:
            return value
        allowed = self.ALLOWED_BY_REQUESTER.get(requester.role, set())
        if value not in allowed:
            raise serializers.ValidationError("You cannot assign this role.")
        if self.instance and self.instance.role != value:
            if self.instance.role not in allowed:
                raise serializers.ValidationError("You cannot change the role of this user.")
        return value

    def validate(self, attrs):
        if self.instance is None:
            if not attrs.get("email"):
                raise serializers.ValidationError({"email": "Email is required."})
            if not attrs.get("password"):
                raise serializers.ValidationError({"password": "Password is required."})
            if attrs.get("role") == User.Role.CUSTOMER:
                raise serializers.ValidationError({"role": "Customers are not staff members."})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop("password")
        requester = self.context["request"].user
        restaurant = requester.restaurant
        if restaurant is None:
            restaurant = validated_data.get("restaurant")
        return User.objects.create_user(password=password, restaurant=restaurant, **validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for key, value in validated_data.items():
            setattr(instance, key, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance
