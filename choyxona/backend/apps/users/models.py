import secrets
from datetime import timedelta

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create_user(self, email, password, **extra):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email).lower()
        username = extra.pop("username", None) or email.split("@")[0]
        base_username = username
        counter = 1
        while self.model.objects.filter(username=username).exclude(email=email).exists():
            username = f"{base_username}{counter}"
            counter += 1
        user = self.model(email=email, username=username, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("role", User.Role.CUSTOMER)
        return self._create_user(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("role", User.Role.SUPER_ADMIN)
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        extra.setdefault("is_active", True)
        if extra.get("is_staff") is not True or extra.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_staff and is_superuser set to True")
        return self._create_user(email, password, **extra)


class User(AbstractUser):
    class Role(models.TextChoices):
        SUPER_ADMIN = "SUPER_ADMIN", "Super Admin"
        OWNER = "OWNER", "Owner"
        MANAGER = "MANAGER", "Manager"
        WAITER = "WAITER", "Waiter"
        COOK = "COOK", "Cook"
        CASHIER = "CASHIER", "Cashier"
        WAREHOUSE_MANAGER = "WAREHOUSE_MANAGER", "Warehouse Manager"
        CUSTOMER = "CUSTOMER", "Customer"

    STAFF_ROLES = (
        Role.SUPER_ADMIN,
        Role.OWNER,
        Role.MANAGER,
        Role.WAITER,
        Role.COOK,
        Role.CASHIER,
        Role.WAREHOUSE_MANAGER,
    )
    MANAGEMENT_ROLES = (Role.SUPER_ADMIN, Role.OWNER, Role.MANAGER)

    username = models.CharField(max_length=150, unique=True, null=True, blank=True)
    email = models.EmailField("email address", unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER, db_index=True)
    restaurant = models.ForeignKey(
        "restaurants.Restaurant", on_delete=models.SET_NULL, null=True, blank=True, related_name="staff"
    )
    phone = models.CharField(max_length=32, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    language = models.CharField(max_length=2, choices=[("uz", "O'zbekcha"), ("ru", "Русский")], default="uz")
    telegram_id = models.BigIntegerField(unique=True, null=True, blank=True, db_index=True)
    telegram_username = models.CharField(max_length=64, blank=True)
    telegram_link_code = models.CharField(max_length=16, blank=True, db_index=True)
    telegram_link_expires = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    class Meta:
        ordering = ["-date_joined"]
        verbose_name = "User"
        verbose_name_plural = "Users"

    def __str__(self):
        return f"{self.full_name} ({self.get_role_display()})"

    @property
    def full_name(self):
        name = self.get_full_name().strip()
        return name or self.email

    @property
    def is_staff_role(self):
        return self.role in self.STAFF_ROLES

    @property
    def is_management(self):
        return self.role in self.MANAGEMENT_ROLES or self.is_superuser

    def generate_telegram_link_code(self):
        code = secrets.token_hex(4).upper()
        self.telegram_link_code = code
        self.telegram_link_expires = timezone.now() + timedelta(minutes=15)
        self.save(update_fields=["telegram_link_code", "telegram_link_expires"])
        return code
