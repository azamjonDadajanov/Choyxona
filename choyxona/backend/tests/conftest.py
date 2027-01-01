from datetime import time
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.menu.models import Category, MenuItem
from apps.recipes.models import RecipeItem
from apps.restaurants.models import Restaurant
from apps.tables.models import Table
from apps.users.models import User
from apps.warehouse.models import Ingredient

PASSWORD = "StrongPass123!"


@pytest.fixture
def api():
    return APIClient()


@pytest.fixture
def restaurant(db):
    return Restaurant.objects.create(
        name="Test Choyxona",
        address="Test street 1",
        phone="+998901234567",
        working_hours_open=time(9, 0),
        working_hours_close=time(23, 0),
        working_days=[0, 1, 2, 3, 4, 5, 6],
    )


@pytest.fixture
def other_restaurant(db):
    return Restaurant.objects.create(
        name="Other Choyxona",
        working_hours_open=time(9, 0),
        working_hours_close=time(23, 0),
    )


def _make_user(email, role, restaurant, **extra):
    return User.objects.create_user(email=email, password=PASSWORD, role=role, restaurant=restaurant, **extra)


@pytest.fixture
def owner(db, restaurant):
    return _make_user("owner@test.uz", User.Role.OWNER, restaurant, first_name="Owner")


@pytest.fixture
def manager(db, restaurant):
    return _make_user("manager@test.uz", User.Role.MANAGER, restaurant, first_name="Manager")


@pytest.fixture
def waiter(db, restaurant):
    return _make_user("waiter@test.uz", User.Role.WAITER, restaurant, first_name="Waiter")


@pytest.fixture
def cook(db, restaurant):
    return _make_user("cook@test.uz", User.Role.COOK, restaurant, first_name="Cook")


@pytest.fixture
def cashier(db, restaurant):
    return _make_user("cashier@test.uz", User.Role.CASHIER, restaurant, first_name="Cashier")


@pytest.fixture
def warehouse_user(db, restaurant):
    return _make_user("warehouse@test.uz", User.Role.WAREHOUSE_MANAGER, restaurant, first_name="Warehouse")


@pytest.fixture
def customer(db, restaurant):
    return _make_user("customer@test.uz", User.Role.CUSTOMER, restaurant, first_name="Customer", phone="+998901112233")


@pytest.fixture
def other_customer(db, restaurant):
    return _make_user("customer2@test.uz", User.Role.CUSTOMER, restaurant, first_name="Other")


@pytest.fixture
def other_owner(db, other_restaurant):
    return _make_user("owner@other.uz", User.Role.OWNER, other_restaurant, first_name="OtherOwner")


@pytest.fixture
def client_for():
    def _make(user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    return _make


@pytest.fixture
def category(db, restaurant):
    return Category.objects.create(restaurant=restaurant, name="Main dishes", sort_order=1)


@pytest.fixture
def menu_item(db, restaurant, category):
    return MenuItem.objects.create(
        restaurant=restaurant,
        category=category,
        name="Osh (Plov)",
        name_ru="Плов",
        price=Decimal("30000"),
        prep_time_minutes=20,
        is_featured=True,
    )


@pytest.fixture
def drink(db, restaurant, category):
    return MenuItem.objects.create(
        restaurant=restaurant,
        category=category,
        name="Green Tea",
        price=Decimal("6000"),
        prep_time_minutes=5,
    )


@pytest.fixture
def ingredient(db, restaurant):
    return Ingredient.objects.create(
        restaurant=restaurant,
        name="Rice",
        unit="KG",
        current_stock=Decimal("10"),
        min_stock=Decimal("2"),
        purchase_price=Decimal("5000"),
    )


@pytest.fixture
def recipe(db, restaurant, menu_item, ingredient):
    return RecipeItem.objects.create(
        restaurant=restaurant, menu_item=menu_item, ingredient=ingredient, quantity=Decimal("0.2")
    )


@pytest.fixture
def table(db, restaurant):
    return Table.objects.create(restaurant=restaurant, number="1", capacity=4, table_type="REGULAR")


@pytest.fixture
def big_table(db, restaurant):
    return Table.objects.create(restaurant=restaurant, number="2", capacity=8, table_type="VIP")


@pytest.fixture
def auth_headers():
    return {"HTTP_X_BOT_TOKEN": "test-bot-api-key"}
